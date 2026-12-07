"""Hash de senhas existente, isolado conforme o DCP de AD.02."""
from backend.db import password_hash


class CriptografiaService:
    @staticmethod
    def gerarHash(senha):
        return password_hash(senha)
