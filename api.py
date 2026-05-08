import requests as req
import json
from typing import Protocol

import mysql.connector as mysql

def generateNWSRequest(url: str) -> dict[str] | None:
    req_headers = {
        "Accept": "application/ld+json", 
        "User-Agent": "(CIS 388, mgarre01@rams.shepherd.edu)"
    }

    try:
        response: req.Response = req.get(url, headers=req_headers)
    except:
        print("NWS request was unsuccessful - please try again later.")
        return None

    return dict(json.loads(response.text))


class DatabaseInterface(Protocol):
    @property
    def id(self): return self.__id
    @id.setter
    def id(self, value): self.__id = value
    @id.deleter
    def id(self): del self.__id

    def dataIdentification(self) -> tuple[str, tuple]: ...
    def dataInsertion(self) -> tuple[str, tuple]: ...

    def dataQuery(self) -> tuple[str, tuple]: ...
    def dataResponse(self, response: list[tuple]) -> None: ...

class DatabaseAPI:
    def __init__(self):
        db_data = {
            "host": "localhost",
            "username": "cis388",
            "password": "shepherd",
            "database": "weather",
            "time_zone": "+00:00"
        }

        self.db: mysql.MySQLConnection = mysql.connect(**db_data)

    def __del__(self):
        if self.db.is_connected():
            self.db.close()

    def check(self, dbi: DatabaseInterface):
        if dbi is None: return False
        cursor = self.db.cursor()

        cursor.execute(*dbi.dataIdentification())
        result = cursor.fetchone()
        cursor.close()

        if result is None: return False
        dbi.id = result[0] if len(result) == 1 else result
        return True
    
    def checkAll(self, dbi_list: list[DatabaseInterface]):
        for dbi in dbi_list:
            if dbi is not None: self.check(dbi)

    def checkInsert(self, dbi: DatabaseInterface):
        if dbi is None: return False
        in_db = self.check(dbi)
        if dbi.dataInsertion() is None: return True

        if not in_db:
            cursor = self.db.cursor()

            # Insert if not found
            cursor.execute(*dbi.dataInsertion())
            self.db.commit()

            # Check again to get id
            cursor.close()
            self.check(dbi)

        return in_db

    def insertAll(self, dbis: list[DatabaseInterface] | tuple[str, list[tuple]]):
        dbis_stmt_data: tuple[str, list[tuple]] = dbis
        if type(dbis) is not tuple:
            try: iter(dbis)
            except: return
            dbis = list(filter(lambda d: getattr(d, "id", None) is None, dbis))
            if len(dbis) == 0 or None in dbis: return
            dbis_stmt_data = (dbis[0].dataInsertion()[0], [dbi.dataInsertion()[1] for dbi in dbis])

        cursor = self.db.cursor()

        cursor.executemany(*dbis_stmt_data)
        self.db.commit()

        cursor.close()
    
    def query(self, dbi: DatabaseInterface):
        if dbi is None: return

        cursor = self.db.cursor()

        cursor.execute(*dbi.dataQuery())
        result = cursor.fetchall()

        cursor.close()
        dbi.dataResponse(result)