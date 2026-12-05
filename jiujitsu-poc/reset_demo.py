from backend.db import DB, init
if __name__=='__main__':
    if input('Apagar todos os dados de demonstração? Digite SIM: ')=='SIM':
        DB.unlink(missing_ok=True); init(); print('Dados de demonstração restaurados.')
    else: print('Operação cancelada.')
