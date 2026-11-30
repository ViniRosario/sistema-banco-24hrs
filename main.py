# Para abrir o UESC-Banco 24h, execute este arquivo: python main.py
from banco.banco24h import Banco24H
from banco.interface.app import App

if __name__ == "__main__":
    App(Banco24H()).mainloop()
