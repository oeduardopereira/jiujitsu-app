"""Endpoints e autorização HTTP: estoque."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.models.estoque import SaleData, StockData
from backend.services.estoque import EstoqueService
from fastapi import Request


router = APIRouter()


class EstoqueController:
    @staticmethod
    @router.get('/api/stock')
    def consultar(request:Request):
        with tx() as c: user(c,request,*MANAGEMENT); return EstoqueService.consultar(c)
    @staticmethod
    @router.post('/api/stock')
    def criar(d:StockData,request:Request):
        with tx(True) as c: return EstoqueService.salvar(c,d,user(c,request,*MANAGEMENT))
    @staticmethod
    @router.put('/api/stock/{id}')
    def atualizar(id:int,d:StockData,request:Request):
        with tx(True) as c: return EstoqueService.salvar(c,d,user(c,request,*MANAGEMENT),id)
    @staticmethod
    @router.post('/api/stock/sales')
    def vender(d:SaleData,request:Request):
        with tx(True) as c: return EstoqueService.vender(c,d,user(c,request,*MANAGEMENT))
