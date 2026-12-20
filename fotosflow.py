"""FotosFlow - telinha de gerenciamento para edicao de fotos em massa.

Uso: python fotosflow.py
Sem argumentos abre a janela. Com --pasta CAMINHO roda direto no terminal.
"""
from __future__ import annotations

import argparse
import threading
from pathlib import Path

from editor import Ajustes, listar_fotos, processar_pasta


def rodar_terminal(pasta: Path, intensidade: float) -> None:
    ajustes = Ajustes(intensidade=intensidade)
    prontas, revisar, erros = processar_pasta(
        pasta, ajustes, progresso=lambda i, n, nome: print(f"[{i}/{n}] {nome}")
    )
    print(f"\nPronto: {prontas} foto(s) em editadas/fotos prontas, "
          f"{revisar} em editadas/para revisar (borradas, com nitidez extra)")
    for erro in erros:
        print("Erro:", erro)


def abrir_janela() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    janela = tk.Tk()
    janela.title("FotosFlow")
    janela.geometry("520x420")
    janela.minsize(460, 380)

    pasta_var = tk.StringVar()
    intensidade_var = tk.DoubleVar(value=1.0)
    status_var = tk.StringVar(value="Selecione a pasta com as fotos para comecar.")

    tk.Label(janela, text="FotosFlow", font=("TkDefaultFont", 20, "bold")).pack(pady=(16, 2))
    tk.Label(janela, text="Edicao automatica em massa: luz, cor e nitidez").pack(pady=(0, 14))

    linha = tk.Frame(janela)
    linha.pack(fill="x", padx=16)
    tk.Entry(linha, textvariable=pasta_var).pack(side="left", fill="x", expand=True)

    def escolher():
        escolhida = filedialog.askdirectory(title="Selecione a pasta das fotos")
        if escolhida:
            pasta_var.set(escolhida)
            qtd = len(listar_fotos(Path(escolhida)))
            status_var.set(f"{qtd} foto(s) encontrada(s) na pasta.")

    tk.Button(linha, text="Selecionar pasta", command=escolher).pack(side="left", padx=(8, 0))

    tk.Label(janela, text="Intensidade da edicao").pack(pady=(16, 0))
    tk.Scale(janela, from_=0.0, to=2.0, resolution=0.1, orient="horizontal",
             variable=intensidade_var, length=320).pack()
    tk.Label(janela, text="1.0 = padrao  |  menor = mais suave  |  maior = mais forte").pack()

    barra = ttk.Progressbar(janela, length=420)
    barra.pack(pady=16)
    tk.Label(janela, textvariable=status_var, wraplength=460).pack(padx=16)

    def editar():
        pasta = Path(pasta_var.get().strip())
        if not pasta.is_dir():
            messagebox.showwarning("FotosFlow", "Selecione uma pasta valida primeiro.")
            return
        botao.config(state="disabled")

        def progresso(i, n, nome):
            janela.after(0, lambda: (barra.config(maximum=n, value=i),
                                     status_var.set(f"Editando {i} de {n}: {nome}")))

        def trabalho():
            prontas, revisar, erros = processar_pasta(pasta, Ajustes(intensidade=intensidade_var.get()), progresso)
            msg = (f"Pronto: {prontas} em editadas/fotos prontas, "
                   f"{revisar} em editadas/para revisar")
            if erros:
                msg += f"\n{len(erros)} erro(s): " + "; ".join(erros[:3])
            janela.after(0, lambda: (status_var.set(msg), botao.config(state="normal")))

        threading.Thread(target=trabalho, daemon=True).start()

    botao = tk.Button(janela, text="Editar fotos", command=editar, height=2, width=24)
    botao.pack(pady=14)
    tk.Label(janela, text="Os originais nunca sao alterados.").pack()
    janela.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FotosFlow")
    parser.add_argument("--pasta", help="pasta das fotos (sem isso, abre a janela)")
    parser.add_argument("--intensidade", type=float, default=1.0)
    args = parser.parse_args()
    if args.pasta:
        rodar_terminal(Path(args.pasta), args.intensidade)
    else:
        abrir_janela()
