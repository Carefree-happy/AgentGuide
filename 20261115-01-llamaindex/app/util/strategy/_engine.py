from abc import ABC, abstractmethod


class VectorStore(ABC):

    @abstractmethod
    def search(
        self,
        vector,
        collection_name,
        top_k=3,
        **kwargs
    ):
        pass

    @abstractmethod
    def upsert(
        self,
        collection_name,
        data,
        **kwargs
    ):
        pass

    @abstractmethod
    def delete(
        self,
        collection_name,
        ids,
        **kwargs
    ):
        pass