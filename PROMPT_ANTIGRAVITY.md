# Prompt para o Antigravity

Cole o texto abaixo no Antigravity, com esta pasta aberta, para ele fazer as
ligações finais no seu notebook:

---

Este é o FotosFlow, um aplicativo Python de edição de fotos em massa com
janela Tkinter (`fotosflow.py`) e núcleo de edição em `editor.py`
(Pillow + numpy, rawpy opcional para RAW). O ambiente é Ubuntu, Python em
ambiente virtual isolado (não altere o Python do sistema).

Faça o seguinte, sem mudar o comportamento atual da edição:

1. Crie o ambiente virtual `.venv` se ele não existir, ative e instale
   `requirements.txt`. Se eu tiver fotos RAW, instale também o `rawpy`.
2. Rode `python fotosflow.py` e confirme que a janela abre sem erro.
   Se der erro de Tkinter, instale o pacote do sistema `python3-tk`
   (me peça a senha do sudo, não tente contornar).
3. Teste o modo terminal com uma pasta de teste com 2 ou 3 fotos JPEG:
   `python fotosflow.py --pasta <pasta> --intensidade 1.0`
   e confirme que foram criadas as subpastas `editadas/fotos prontas/`
   (fotos nitidas) e `editadas/para revisar/` (fotos detectadas como
   borradas, que recebem nitidez extra).
4. Se algo falhar, corrija o código mantendo a estrutura atual
   (`editor.py` sem interface, `fotosflow.py` só com janela/terminal)
   e me explique em português simples o que foi corrigido.
5. Não coloque nenhuma chave de API no código e não adicione serviços
   pagos. O app deve continuar rodando offline e de graça.
