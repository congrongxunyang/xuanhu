import os
import re
import requests
import shutil
import threading
from typing import Dict
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from Internet.Internet_prompt import extract_question
from Internet.retrieve_Internet import retrieve_html
from client.clientfactory import Clientfactory
from env import get_app_root

_SAVE_PATH = os.path.join(get_app_root(), "data/cache/internet")



def safe_filename(name: str) -> str:
    """清洗非法文件名"""
    return re.sub(r'[\\/:*?"<>|]', "_", name)[:100]


def ensure_dir(path):
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(path, exist_ok=True)


def has_html_files(path):
    return any(f.endswith(".html") for f in os.listdir(path)) if os.path.exists(path) else False



def InternetSearchChain(question, history):
    ensure_dir(_SAVE_PATH)

    whole_question = extract_question(question, history)
    question_list = re.split(r"[;；]", whole_question)

    links: Dict[str, str] = {}
    lock = threading.Lock()
    threads = []

    for q in question_list:
        q = q.strip()
        if not q:
            continue

        threads.append(threading.Thread(target=search_bing, args=(q, links, lock)))
        threads.append(threading.Thread(target=search_baidu, args=(q, links, lock)))

    # 启动线程
    for t in threads:
        t.start()

    for t in threads:
        t.join()

    # 构造 prompt
    if has_html_files(_SAVE_PATH):
        try:
            docs, context = retrieve_html(question)
            prompt = f"结合以下资料回答问题：\n{context}\n问题：{question}"
        except Exception as e:
            print("RAG解析失败:", e)
            prompt = question
    else:
        prompt = question

    response = Clientfactory().get_client().chat_with_ai_stream(prompt)
    return response, links, has_html_files(_SAVE_PATH)



def fetch_and_save(url, title, links, lock):
    """下载网页并保存"""
    try:
        resp = requests.get(url, timeout=8)
        if resp.status_code != 200 or not resp.text:
            return

        filename = os.path.join(_SAVE_PATH, safe_filename(title) + ".html")

        with open(filename, "w", encoding="utf-8") as f:
            f.write(resp.text)

        with lock:
            if url not in links:
                links[url] = title

        print(f"✔ Saved: {title}")

    except Exception as e:
        print(f" 下载失败 {url} -> {e}")


def search_bing(query, links, lock, num_results=3):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    url = f"https://www.bing.com/search?q={query}"

    try:
        resp = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")

        items = soup.select("li.b_algo")
        if not items:
            print("⚠ Bing结构可能变了")
            return

        for item in items[:num_results]:
            a_tag = item.find("a")
            if not a_tag:
                continue

            title = a_tag.text.strip()
            link = a_tag.get("href")

            if link:
                fetch_and_save(link, title, links, lock)

    except Exception as e:
        print(" Bing搜索失败:", e)


def search_baidu(query, links, lock, num_results=3):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    url = f"https://www.baidu.com/s?wd={query}"

    try:
        resp = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")

        items = soup.select("div.result")
        if not items:
            print("⚠ 百度结构可能变了")
            return

        count = 0
        for item in items:
            if count >= num_results:
                break

            a_tag = item.find("a")
            if not a_tag:
                continue

            title = a_tag.text.strip()
            fake_link = a_tag.get("href")

            #  解析百度真实链接
            real_link = resolve_baidu_url(fake_link)

            if real_link:
                fetch_and_save(real_link, title, links, lock)
                count += 1

    except Exception as e:
        print(" 百度搜索失败:", e)


def resolve_baidu_url(url):
    """解析百度跳转链接"""
    try:
        resp = requests.get(url, allow_redirects=False, timeout=5)
        return resp.headers.get("Location")
    except:
        return None