# Para abrir o UESC-Banco 24h, execute este arquivo: python main.py
from banco import Banco24H
from gui import App

if __name__ == "__main__":
    App(Banco24H()).mainloop()
