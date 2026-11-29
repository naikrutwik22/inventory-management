"""Delay Atlas DNS/connection setup until a database operation is requested.

The HTTP app, configuration and error responses must still start when Atlas is
unavailable. PyMongo errors are handled by the API, never embedded in the UI.
"""
import threading
from pymongo import MongoClient
from pymongo.errors import ConfigurationError
import certifi


class LazyDatabase:
    def __init__(self, uri, name):
        self.uri=uri;self.name=name;self._db=None;self._lock=threading.Lock()

    def connect(self):
        if self._db is None:
            with self._lock:
                if self._db is None:
                    if not self.uri:raise ConfigurationError('MongoDB URI is not configured')
                    client=MongoClient(self.uri,serverSelectionTimeoutMS=4000,connectTimeoutMS=4000,tlsCAFile=certifi.where())
                    self._db=client[self.name]
        return self._db

    def __getitem__(self,name):return LazyCollection(self,name)
    def __getattr__(self,name):return getattr(self.connect(),name)


class LazyCollection:
    def __init__(self,database,name):self.database=database;self.name=name
    def __getattr__(self,name):return getattr(self.database.connect()[self.name],name)
