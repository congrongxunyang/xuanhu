'''联网搜索的RAG检索模型类'''
from model.model_base import Modelbase
from model.model_base import ModelStatus

import os
from env import get_app_root

from langchain_community.embeddings import ModelScopeEmbeddings
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_community.document_loaders import DirectoryLoader, MHTMLLoader, UnstructuredHTMLLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores.faiss import FAISS

from config.config import Config

# 检索模型
class InternetModel(Modelbase):
    
    _retriever: VectorStoreRetriever

    def __init__(self,*args,**krgs):
        super().__init__(*args,**krgs)

        # 此处请自行改成下载embedding模型的位置
        self._embedding_model_path =Config.get_instance().get_with_nested_params("model", "embedding", "model-name")
        self._text_splitter = RecursiveCharacterTextSplitter
        #self._embedding = OpenAIEmbeddings()
        self._embedding = ModelScopeEmbeddings(model_id=self._embedding_model_path)
        self._data_path = os.path.join(get_app_root(), "data/cache/internet")
        
        #self._logger: Logger = Logger("rag_retriever")

    # 建立向量库
    def build(self):
        self._model_status = ModelStatus.BUILDING
        try:
            # 加载html文件
            html_loader = DirectoryLoader(
                self._data_path, 
                glob="**/*.html", 
                loader_cls=UnstructuredHTMLLoader, 
                silent_errors=True, 
                use_multithreading=True
            )
            html_docs = html_loader.load()
            
            mhtml_loader = DirectoryLoader(
                self._data_path, 
                glob="**/*.mhtml", 
                loader_cls=MHTMLLoader, 
                silent_errors=True, 
                use_multithreading=True
            )
            mhtml_docs = mhtml_loader.load()
            
            # 合并文档
            docs = html_docs + mhtml_docs
            
            if not docs:
                print("警告：未找到任何 HTML/MHTML 文件用于联网搜索增强。")
                self._retriever = None
                self._model_status = ModelStatus.READY
                return

            # 创建一个 RecursiveCharacterTextSplitter 对象
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=100)
            splits = text_splitter.split_documents(docs)
            
            # 【核心修改】数据清洗：过滤掉空内容或过短的片段，防止 Embedding 模型报错
            cleaned_splits = []
            for split in splits:
                content = split.page_content.strip()
                # 设定最小长度阈值（例如50个字符），避免无意义的导航栏或广告碎片
                if len(content) > 50:
                    cleaned_splits.append(split)
            
            if not cleaned_splits:
                print("警告：抓取的内容经清洗后为空，将跳过向量库构建。")
                self._retriever = None
                self._model_status = ModelStatus.READY
                return

            # 使用 FAISS 创建一个向量数据库
            vectorstore = FAISS.from_documents(documents=cleaned_splits, embedding=self._embedding)
            # 将向量存储转换为检索器
            self._retriever = vectorstore.as_retriever(search_kwargs={"k": 6})
            self._model_status = ModelStatus.READY
            
        except Exception as e:
            print(f"联网搜索向量库构建失败: {str(e)}")
            import traceback
            traceback.print_exc()
            # 失败时置空 retriever，避免后续调用崩溃
            self._retriever = None
            self._model_status = ModelStatus.FAILED

        
    @property
    def retriever(self)-> VectorStoreRetriever:
        self.build()
        return self._retriever

INSTANCE = InternetModel()