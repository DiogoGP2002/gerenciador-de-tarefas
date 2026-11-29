# ==========================================
# GERENCIADOR DE TAREFAS - INTERFACE GRÁFICA
# ==========================================

import json
import os
import tkinter as tk
import unicodedata
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tarefas.json")

# ==========================================
# CONSTANTES
# ==========================================

ORDEM_PRIORIDADE = {"urgente": 1, "alta": 2, "media": 3, "baixa": 4}
ROTULO_PRIORIDADE = {"urgente": "Urgente", "alta": "Alta", "media": "Média", "baixa": "Baixa"}
ICONE_PRIORIDADE = {"urgente": "▲▲", "alta": "▲", "media": "◆", "baixa": "▽"}
STATUS = ["Pendente", "Em andamento", "Atrasada", "Concluída"]


def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto).strip().lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


# ==========================================
# LÓGICA (mesma regra de negócio do original,
# agora sem print/input: erros viram ValueError)
# ==========================================

class Tarefa:
    def __init__(self, id, titulo, descricao, prioridade, prazo):
        self.data_criacao = date.today()
        self.prazo = self.validar_prazo(prazo)
        self.prioridade = self.validar_prioridade(prioridade)

        self.id = id
        self.titulo = titulo
        self.descricao = descricao
        self.concluida = False
        self.iniciada = False
        self.historico = []

        self.registrar_alteracao("Criação", "—", "Tarefa criada")

    # ---------- validações ----------

    @staticmethod
    def parse_data(texto):
        try:
            return datetime.strptime(texto.strip(), "%d/%m/%Y").date()
        except ValueError:
            raise ValueError("Data inválida. Use o formato DD/MM/AAAA.")

    @classmethod
    def validar_prazo(cls, texto):
        prazo = cls.parse_data(texto)
        if prazo < date.today():
            raise ValueError("O prazo não pode ser anterior à data atual.")
        return prazo

    @staticmethod
    def validar_prioridade(texto):
        prioridade = normalizar(texto)
        if prioridade not in ORDEM_PRIORIDADE:
            raise ValueError("Prioridade não aceita.")
        return prioridade

    # ---------- comportamento ----------

    def concluir_tarefa(self):
        self.concluida = True
        self.iniciada = False

    def reabrir_tarefa(self):
        self.concluida = False

    def iniciar(self):
        if date.today() > self.prazo:
            raise ValueError("Não foi possível iniciar. Tarefa atrasada!")
        self.iniciada = True

    def desativar(self):
        self.iniciada = False

    def obter_status(self):
        if self.concluida:
            return "Concluída"
        if date.today() > self.prazo:
            return "Atrasada"
        if self.iniciada:
            return "Em andamento"
        return "Pendente"

    def registrar_alteracao(self, campo, valor_antigo, valor_novo):
        self.historico.append({
            "Data": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "Campo": campo,
            "Valor antigo": valor_antigo,
            "Valor novo": valor_novo,
        })

    # ---------- persistência ----------

    def to_dict(self):
        return {
            "id": self.id,
            "titulo": self.titulo,
            "descricao": self.descricao,
            "prioridade": self.prioridade,
            "data_criacao": self.data_criacao.isoformat(),
            "prazo": self.prazo.isoformat(),
            "concluida": self.concluida,
            "iniciada": self.iniciada,
            "historico": self.historico,
        }

    @classmethod
    def from_dict(cls, d):
        tarefa = cls.__new__(cls)
        tarefa.id = d["id"]
        tarefa.titulo = d["titulo"]
        tarefa.descricao = d["descricao"]
        tarefa.prioridade = d["prioridade"]
        tarefa.data_criacao = date.fromisoformat(d["data_criacao"])
        tarefa.prazo = date.fromisoformat(d["prazo"])
        tarefa.concluida = d["concluida"]
        tarefa.iniciada = d["iniciada"]
        tarefa.historico = d.get("historico", [])
        return tarefa


class GerenciadorTarefas:
    def __init__(self, arquivo=ARQUIVO):
        self.arquivo = arquivo
        self.tarefas = []

        if os.path.exists(arquivo):
            self.carregar()
        else:
            self._dados_exemplo()
            self.salvar()

    # ---------- persistência ----------

    def carregar(self):
        try:
            with open(self.arquivo, "r", encoding="utf-8") as f:
                self.tarefas = [Tarefa.from_dict(d) for d in json.load(f)]
        except (OSError, ValueError, KeyError):
            self.tarefas = []

    def salvar(self):
        try:
            with open(self.arquivo, "w", encoding="utf-8") as f:
                json.dump([t.to_dict() for t in self.tarefas], f,
                          ensure_ascii=False, indent=2)
        except OSError as erro:
            raise ValueError(f"Não foi possível salvar: {erro}")

    def _dados_exemplo(self):
        hoje = date.today()
        exemplos = [
            ("Estudar Python", "Revisar POO, módulos e tratamento de erros.", "Alta", 5),
            ("Finalizar projeto", "Entregar a versão final com documentação.", "Urgente", 2),
            ("Estudar SQL", "Joins, subconsultas e agregações.", "Média", 10),
            ("Estudar Cloud", "Fundamentos de computação em nuvem.", "Baixa", 20),
        ]
        for titulo, descricao, prioridade, dias in exemplos:
            prazo = (hoje + timedelta(days=dias)).strftime("%d/%m/%Y")
            self.adicionar_tarefa(titulo, descricao, prioridade, prazo)

        self.alternar_andamento(1)
        self.alternar_conclusao(4)

    # ---------- CRUD ----------

    def proximo_id(self):
        return max((t.id for t in self.tarefas), default=0) + 1

    def buscar_tarefa(self, id):
        for tarefa in self.tarefas:
            if tarefa.id == id:
                return tarefa
        return None

    def _obter(self, id):
        tarefa = self.buscar_tarefa(id)
        if tarefa is None:
            raise ValueError(f"ID {id} não encontrado!")
        return tarefa

    def adicionar_tarefa(self, titulo, descricao, prioridade, prazo):
        if not titulo.strip():
            raise ValueError("Informe o título da tarefa.")
        if not descricao.strip():
            raise ValueError("Informe a descrição da tarefa.")
        if not prioridade.strip():
            raise ValueError("Informe a prioridade da tarefa.")
        if not prazo.strip():
            raise ValueError("Informe o prazo da tarefa.")

        tarefa = Tarefa(self.proximo_id(), titulo.strip(), descricao.strip(),
                        prioridade, prazo)
        self.tarefas.append(tarefa)
        return tarefa

    def remover_tarefa(self, id):
        self.tarefas.remove(self._obter(id))

    def editar_tarefa(self, id, titulo, descricao, prioridade, prazo):
        """Retorna True se algo foi alterado."""
        tarefa = self._obter(id)

        titulo = titulo.strip()
        descricao = descricao.strip()
        if not titulo:
            raise ValueError("Informe o título da tarefa.")
        if not descricao:
            raise ValueError("Informe a descrição da tarefa.")

        nova_prioridade = Tarefa.validar_prioridade(prioridade)
        novo_prazo = Tarefa.parse_data(prazo)
        if novo_prazo != tarefa.prazo and novo_prazo < date.today():
            raise ValueError("O prazo não pode ser anterior à data atual.")

        mudou = False

        if titulo != tarefa.titulo:
            tarefa.registrar_alteracao("Título", tarefa.titulo, titulo)
            tarefa.titulo = titulo
            mudou = True

        if descricao != tarefa.descricao:
            tarefa.registrar_alteracao("Descrição", tarefa.descricao, descricao)
            tarefa.descricao = descricao
            mudou = True

        if nova_prioridade != tarefa.prioridade:
            tarefa.registrar_alteracao(
                "Prioridade",
                ROTULO_PRIORIDADE[tarefa.prioridade],
                ROTULO_PRIORIDADE[nova_prioridade],
            )
            tarefa.prioridade = nova_prioridade
            mudou = True

        if novo_prazo != tarefa.prazo:
            tarefa.registrar_alteracao(
                "Prazo",
                tarefa.prazo.strftime("%d/%m/%Y"),
                novo_prazo.strftime("%d/%m/%Y"),
            )
            tarefa.prazo = novo_prazo
            mudou = True

        return mudou

    # ---------- status ----------

    def alternar_conclusao(self, id):
        tarefa = self._obter(id)
        antigo = tarefa.obter_status()

        if tarefa.concluida:
            tarefa.reabrir_tarefa()
        else:
            tarefa.concluir_tarefa()

        tarefa.registrar_alteracao("Status", antigo, tarefa.obter_status())
        return tarefa.obter_status()

    def alternar_andamento(self, id):
        tarefa = self._obter(id)

        if tarefa.concluida:
            raise ValueError("Tarefa já concluída!")

        antigo = tarefa.obter_status()

        if tarefa.iniciada:
            tarefa.desativar()
        else:
            tarefa.iniciar()

        atual = tarefa.obter_status()
        if antigo != atual:
            tarefa.registrar_alteracao("Status", antigo, atual)
        return atual

    # ---------- consultas ----------

    def filtrar_tarefas(self, status="Todas", prioridade="Todas", termo=""):
        termo = normalizar(termo)
        resultado = []

        for t in self.tarefas:
            if status != "Todas" and t.obter_status() != status:
                continue
            if prioridade != "Todas" and t.prioridade != normalizar(prioridade):
                continue
            if termo and termo not in normalizar(f"{t.titulo} {t.descricao}"):
                continue
            resultado.append(t)

        return resultado

    @staticmethod
    def ordenar_tarefas(tarefas, criterio="Prioridade"):
        if criterio == "Prazo":
            chave = lambda t: (t.concluida, t.prazo, ORDEM_PRIORIDADE[t.prioridade])
        elif criterio == "Título":
            chave = lambda t: t.titulo.casefold()
        elif criterio == "Mais recentes":
            chave = lambda t: -t.id
        else:  # Prioridade (igual ao original)
            chave = lambda t: (t.concluida, ORDEM_PRIORIDADE[t.prioridade],
                               t.titulo.casefold())
        return sorted(tarefas, key=chave)

    def estatisticas(self):
        contagem = {s: 0 for s in STATUS}
        for t in self.tarefas:
            contagem[t.obter_status()] += 1
        contagem["Total"] = len(self.tarefas)
        return contagem


# ==========================================
# TEMA
# ==========================================

COR_FUNDO = "#14151f"
COR_MENU = "#1b1c2b"
COR_CARD = "#232539"
COR_CAMPO = "#2b2d45"
COR_HOVER = "#33365a"
COR_DESTAQUE = "#7c83ff"
COR_TEXTO = "#e6e8ff"
COR_SUAVE = "#9a9dbd"
COR_VERDE = "#6fd3a5"
COR_AMARELO = "#e5c76b"
COR_AZUL = "#6cb6ff"
COR_VERMELHO = "#ef7a8c"
COR_LARANJA = "#f0a35e"

FONTE = "Segoe UI"

COR_STATUS = {
    "Pendente": COR_AMARELO,
    "Em andamento": COR_AZUL,
    "Atrasada": COR_VERMELHO,
    "Concluída": COR_VERDE,
}
COR_PRIORIDADE = {
    "urgente": COR_VERMELHO,
    "alta": COR_LARANJA,
    "media": COR_AMARELO,
    "baixa": COR_VERDE,
}


# ==========================================
# COMPONENTES
# ==========================================

def criar_botao(pai, texto, comando, cor=COR_CAMPO, cor_hover=COR_HOVER,
                fg=COR_TEXTO, **kw):
    botao = tk.Button(
        pai, text=texto, command=comando, bg=cor, fg=fg,
        activebackground=cor_hover, activeforeground="white",
        font=(FONTE, 10, "bold"), relief=tk.FLAT, bd=0,
        cursor="hand2", padx=14, pady=8, **kw
    )
    botao.bind("<Enter>", lambda e: botao.config(bg=cor_hover))
    botao.bind("<Leave>", lambda e: botao.config(bg=cor))
    return botao


class BarraProgresso(tk.Canvas):
    """Barra arredondada com animação suave."""

    def __init__(self, pai, **kw):
        super().__init__(pai, height=10, bg=COR_FUNDO, highlightthickness=0, **kw)
        self.alvo = 0.0
        self.atual = 0.0
        self.job = None
        self.bind("<Configure>", lambda e: self.desenhar())

    def definir(self, pct):
        self.alvo = float(pct)
        if self.job:
            self.after_cancel(self.job)
        self._animar()

    def _animar(self):
        diferenca = self.alvo - self.atual
        if abs(diferenca) < 0.5:
            self.atual = self.alvo
            self.job = None
        else:
            self.atual += diferenca * 0.2
            self.job = self.after(16, self._animar)
        self.desenhar()

    def desenhar(self):
        self.delete("all")
        largura = self.winfo_width()
        if largura < 20:
            return
        self.create_line(5, 5, largura - 5, 5, width=10, capstyle="round", fill=COR_CAMPO)
        if self.atual > 0:
            fim = 5 + (largura - 10) * self.atual / 100
            self.create_line(5, 5, max(fim, 6), 5, width=10, capstyle="round",
                             fill=COR_VERDE)


class DialogoTarefa(tk.Toplevel):
    """Janela para criar ou editar uma tarefa."""

    def __init__(self, pai, tarefa=None, ao_salvar=None):
        super().__init__(pai)
        self.tarefa = tarefa
        self.ao_salvar = ao_salvar

        self.title("Editar tarefa" if tarefa else "Nova tarefa")
        self.configure(bg=COR_FUNDO)
        self.geometry("460x560")
        self.resizable(False, False)
        self.transient(pai)
        self.grab_set()

        corpo = tk.Frame(self, bg=COR_FUNDO, padx=28, pady=22)
        corpo.pack(fill="both", expand=True)

        tk.Label(corpo, text="Editar tarefa" if tarefa else "Nova tarefa",
                 bg=COR_FUNDO, fg=COR_TEXTO, font=(FONTE, 17, "bold")
                 ).pack(anchor="w", pady=(0, 10))

        self.e_titulo = self._campo(corpo, "Título", tarefa.titulo if tarefa else "")

        tk.Label(corpo, text="Descrição", bg=COR_FUNDO, fg=COR_SUAVE,
                 font=(FONTE, 9)).pack(anchor="w", pady=(10, 3))
        self.t_desc = tk.Text(corpo, height=5, bg=COR_CAMPO, fg=COR_TEXTO,
                              insertbackground="white", relief=tk.FLAT,
                              font=(FONTE, 10), padx=8, pady=6, wrap="word")
        if tarefa:
            self.t_desc.insert("1.0", tarefa.descricao)
        self.t_desc.pack(fill="x")

        linha = tk.Frame(corpo, bg=COR_FUNDO)
        linha.pack(fill="x", pady=(2, 0))
        esq = tk.Frame(linha, bg=COR_FUNDO)
        esq.pack(side="left", fill="x", expand=True, padx=(0, 8))
        dir_ = tk.Frame(linha, bg=COR_FUNDO)
        dir_.pack(side="left", fill="x", expand=True)

        tk.Label(esq, text="Prioridade", bg=COR_FUNDO, fg=COR_SUAVE,
                 font=(FONTE, 9)).pack(anchor="w", pady=(10, 3))
        self.c_prio = ttk.Combobox(esq, values=list(ROTULO_PRIORIDADE.values()),
                                   state="readonly", font=(FONTE, 10))
        self.c_prio.set(ROTULO_PRIORIDADE[tarefa.prioridade] if tarefa else "Média")
        self.c_prio.pack(fill="x", ipady=4)

        prazo_ini = (tarefa.prazo if tarefa else date.today() + timedelta(days=7))
        self.e_prazo = self._campo(dir_, "Prazo (DD/MM/AAAA)",
                                   prazo_ini.strftime("%d/%m/%Y"))

        botoes = tk.Frame(corpo, bg=COR_FUNDO)
        botoes.pack(side="bottom", fill="x")
        criar_botao(botoes, "Salvar", self.confirmar, cor=COR_DESTAQUE,
                    cor_hover="#9097ff", fg="white").pack(side="right")
        criar_botao(botoes, "Cancelar", self.destroy).pack(side="right", padx=8)

        self.e_titulo.focus_set()
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Control-Return>", lambda e: self.confirmar())

    def _campo(self, pai, rotulo, valor):
        tk.Label(pai, text=rotulo, bg=COR_FUNDO, fg=COR_SUAVE,
                 font=(FONTE, 9)).pack(anchor="w", pady=(10, 3))
        entrada = tk.Entry(pai, bg=COR_CAMPO, fg=COR_TEXTO, insertbackground="white",
                           relief=tk.FLAT, font=(FONTE, 10))
        entrada.insert(0, valor)
        entrada.pack(fill="x", ipady=7)
        return entrada

    def confirmar(self):
        dados = (
            self.e_titulo.get(),
            self.t_desc.get("1.0", "end"),
            self.c_prio.get(),
            self.e_prazo.get(),
        )
        try:
            self.ao_salvar(dados, self.tarefa)
        except ValueError as erro:
            messagebox.showwarning("Atenção", str(erro), parent=self)
            return
        self.destroy()


# ==========================================
# APLICAÇÃO
# ==========================================

FILTROS_MENU = [
    ("Todas", "Todas", "☰"),
    ("Pendentes", "Pendente", "○"),
    ("Em andamento", "Em andamento", "▶"),
    ("Atrasadas", "Atrasada", "!"),
    ("Concluídas", "Concluída", "✓"),
]


class App:
    def __init__(self, root):
        self.root = root
        self.manager = GerenciadorTarefas()
        self.filtro = "Todas"
        self.selecionada = None
        self.botoes_menu = {}
        self.cards = {}
        self._atualizando = False
        self._toast = None
        self._toast_job = None

        root.title("Gerenciador de Tarefas")
        root.geometry("1280x760")
        root.minsize(1180, 680)
        root.configure(bg=COR_FUNDO)

        self.configurar_estilo()
        self.montar_menu()
        self.montar_principal()
        self.atualizar()

        root.bind("<Control-n>", lambda e: self.nova())
        root.bind("<Control-f>", lambda e: self.entrada_busca.focus_set())
        root.bind("<Delete>", lambda e: self.remover()
                  if self.root.focus_get() is not self.entrada_busca else None)

        self._tick()

    # ---------- estilo ----------

    def configurar_estilo(self):
        estilo = ttk.Style()
        estilo.theme_use("clam")

        estilo.configure("Treeview", background=COR_CARD, fieldbackground=COR_CARD,
                         foreground=COR_TEXTO, rowheight=40, borderwidth=0,
                         font=(FONTE, 10))
        estilo.configure("Treeview.Heading", background=COR_MENU, foreground=COR_SUAVE,
                         font=(FONTE, 9, "bold"), relief="flat", borderwidth=0,
                         padding=8)
        estilo.map("Treeview", background=[("selected", COR_HOVER)],
                   foreground=[("selected", "white")])
        estilo.map("Treeview.Heading", background=[("active", COR_MENU)])

        estilo.configure("Vertical.TScrollbar", background=COR_CAMPO,
                         troughcolor=COR_CARD, bordercolor=COR_CARD,
                         arrowcolor=COR_SUAVE, relief="flat")
        estilo.configure("TCombobox", fieldbackground=COR_CAMPO, background=COR_CAMPO,
                         foreground=COR_TEXTO, arrowcolor=COR_TEXTO,
                         bordercolor=COR_CAMPO, lightcolor=COR_CAMPO,
                         darkcolor=COR_CAMPO, selectbackground=COR_CAMPO,
                         selectforeground=COR_TEXTO)
        estilo.map("TCombobox", fieldbackground=[("readonly", COR_CAMPO)],
                   foreground=[("readonly", COR_TEXTO)],
                   selectbackground=[("readonly", COR_CAMPO)])

        self.root.option_add("*TCombobox*Listbox.background", COR_CAMPO)
        self.root.option_add("*TCombobox*Listbox.foreground", COR_TEXTO)
        self.root.option_add("*TCombobox*Listbox.selectBackground", COR_DESTAQUE)
        self.root.option_add("*TCombobox*Listbox.font", (FONTE, 10))

    # ---------- menu lateral ----------

    def montar_menu(self):
        menu = tk.Frame(self.root, bg=COR_MENU, width=240)
        menu.pack(side="left", fill="y")
        menu.pack_propagate(False)

        tk.Label(menu, text="✔  Tarefas", bg=COR_MENU, fg=COR_TEXTO,
                 font=(FONTE, 18, "bold")).pack(anchor="w", padx=24, pady=(30, 4))
        tk.Label(menu, text="Foco no que importa", bg=COR_MENU, fg=COR_SUAVE,
                 font=(FONTE, 9)).pack(anchor="w", padx=26, pady=(0, 30))

        tk.Label(menu, text="VISUALIZAÇÃO", bg=COR_MENU, fg=COR_SUAVE,
                 font=(FONTE, 8, "bold")).pack(anchor="w", padx=26, pady=(0, 8))

        for rotulo, status, icone in FILTROS_MENU:
            botao = tk.Button(
                menu, anchor="w", command=lambda s=status: self.mudar_filtro(s),
                bg=COR_MENU, fg=COR_TEXTO, activebackground=COR_HOVER,
                activeforeground="white", font=(FONTE, 11), relief=tk.FLAT,
                bd=0, cursor="hand2", padx=16, pady=9
            )
            botao.pack(fill="x", padx=12, pady=2)
            botao.bind("<Enter>", lambda e, b=botao, s=status: self._hover_menu(b, s, True))
            botao.bind("<Leave>", lambda e, b=botao, s=status: self._hover_menu(b, s, False))
            self.botoes_menu[status] = (botao, rotulo, icone)

        tk.Label(menu, text="Ctrl+N nova  •  Ctrl+F buscar  •  Del remover",
                 bg=COR_MENU, fg=COR_SUAVE, font=(FONTE, 8)
                 ).pack(side="bottom", pady=18)

    def _hover_menu(self, botao, status, entrando):
        if status == self.filtro:
            return
        botao.config(bg=COR_HOVER if entrando else COR_MENU)

    # ---------- área principal ----------

    def montar_principal(self):
        principal = tk.Frame(self.root, bg=COR_FUNDO)
        principal.pack(side="left", fill="both", expand=True, padx=28, pady=24)

        # cabeçalho
        topo = tk.Frame(principal, bg=COR_FUNDO)
        topo.pack(fill="x")
        textos = tk.Frame(topo, bg=COR_FUNDO)
        textos.pack(side="left")
        self.lbl_titulo = tk.Label(textos, text="", bg=COR_FUNDO, fg=COR_TEXTO,
                                   font=(FONTE, 22, "bold"))
        self.lbl_titulo.pack(anchor="w")
        self.lbl_sub = tk.Label(textos, text="", bg=COR_FUNDO, fg=COR_SUAVE,
                                font=(FONTE, 10))
        self.lbl_sub.pack(anchor="w")
        criar_botao(topo, "+  Nova tarefa", self.nova, cor=COR_DESTAQUE,
                    cor_hover="#9097ff", fg="white").pack(side="right")

        # progresso
        prog = tk.Frame(principal, bg=COR_FUNDO)
        prog.pack(fill="x", pady=(18, 0))
        self.lbl_prog = tk.Label(prog, text="", bg=COR_FUNDO, fg=COR_SUAVE,
                                 font=(FONTE, 9))
        self.lbl_prog.pack(anchor="w", pady=(0, 4))
        self.barra = BarraProgresso(prog)
        self.barra.pack(fill="x")

        # cards
        cards = tk.Frame(principal, bg=COR_FUNDO)
        cards.pack(fill="x", pady=(16, 16))
        for i in range(5):
            cards.columnconfigure(i, weight=1, uniform="card")

        itens = [("Total", "Todas", COR_TEXTO, "Total"),
                 ("Pendente", "Pendente", COR_AMARELO, "Pendentes"),
                 ("Em andamento", "Em andamento", COR_AZUL, "Em andamento"),
                 ("Atrasada", "Atrasada", COR_VERMELHO, "Atrasadas"),
                 ("Concluída", "Concluída", COR_VERDE, "Concluídas")]
        for i, (chave, status, cor, titulo) in enumerate(itens):
            self.criar_card(cards, i, chave, status, cor, titulo)

        # barra de ferramentas
        ferr = tk.Frame(principal, bg=COR_FUNDO)
        ferr.pack(fill="x", pady=(0, 10))

        self.var_busca = tk.StringVar()
        self.var_busca.trace_add("write", lambda *a: self.atualizar())
        self.entrada_busca = tk.Entry(ferr, textvariable=self.var_busca, bg=COR_CAMPO,
                                      fg=COR_TEXTO, insertbackground="white",
                                      relief=tk.FLAT, font=(FONTE, 10), width=30)
        self.entrada_busca.pack(side="left", ipady=7)
        self.entrada_busca.bind("<Escape>", lambda e: self.var_busca.set(""))
        tk.Label(ferr, text="  🔍 Buscar por título ou descrição", bg=COR_FUNDO,
                 fg=COR_SUAVE, font=(FONTE, 9)).pack(side="left")

        self.c_ordem = ttk.Combobox(ferr, values=["Prioridade", "Prazo", "Título",
                                                  "Mais recentes"],
                                    state="readonly", width=14, font=(FONTE, 10))
        self.c_ordem.set("Prioridade")
        self.c_ordem.pack(side="right", ipady=3)
        tk.Label(ferr, text="Ordenar:  ", bg=COR_FUNDO, fg=COR_SUAVE,
                 font=(FONTE, 9)).pack(side="right")

        self.c_prio = ttk.Combobox(ferr, values=["Todas"] + list(ROTULO_PRIORIDADE.values()),
                                   state="readonly", width=10, font=(FONTE, 10))
        self.c_prio.set("Todas")
        self.c_prio.pack(side="right", padx=(0, 18), ipady=3)
        tk.Label(ferr, text="Prioridade:  ", bg=COR_FUNDO, fg=COR_SUAVE,
                 font=(FONTE, 9)).pack(side="right")

        for combo in (self.c_ordem, self.c_prio):
            combo.bind("<<ComboboxSelected>>", lambda e: self.atualizar())

        # corpo
        corpo = tk.Frame(principal, bg=COR_FUNDO)
        corpo.pack(fill="both", expand=True)
        corpo.columnconfigure(0, weight=3)
        corpo.columnconfigure(1, weight=2, minsize=340)
        corpo.rowconfigure(0, weight=1)

        self.montar_tabela(corpo)
        self.montar_detalhes(corpo)

    def criar_card(self, pai, coluna, chave, status, cor, titulo):
        card = tk.Frame(pai, bg=COR_CARD, padx=16, pady=12, cursor="hand2")
        card.grid(row=0, column=coluna, sticky="ew",
                  padx=(0 if coluna == 0 else 6, 0 if coluna == 4 else 6))
        lbl_t = tk.Label(card, text=titulo, bg=COR_CARD, fg=COR_SUAVE, font=(FONTE, 10))
        lbl_t.pack(anchor="w")
        lbl_n = tk.Label(card, text="0", bg=COR_CARD, fg=cor, font=(FONTE, 24, "bold"))
        lbl_n.pack(anchor="w")

        for w in (card, lbl_t, lbl_n):
            w.bind("<Button-1>", lambda e, s=status: self.mudar_filtro(s))
            w.bind("<Enter>", lambda e, c=card, a=lbl_t, b=lbl_n: self._cor_card(c, a, b, COR_HOVER))
            w.bind("<Leave>", lambda e, c=card, a=lbl_t, b=lbl_n: self._cor_card(c, a, b, COR_CARD))
        self.cards[chave] = lbl_n

    @staticmethod
    def _cor_card(card, a, b, cor):
        for w in (card, a, b):
            w.config(bg=cor)

    def montar_tabela(self, pai):
        caixa = tk.Frame(pai, bg=COR_CARD)
        caixa.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        colunas = ("id", "titulo", "prioridade", "prazo", "status")
        self.tabela = ttk.Treeview(caixa, columns=colunas, show="headings",
                                   selectmode="browse")
        cab = {"id": ("#", 45, False), "titulo": ("Tarefa", 220, True),
               "prioridade": ("Prioridade", 105, False), "prazo": ("Prazo", 95, False),
               "status": ("Status", 115, False)}
        for col, (texto, largura, esticar) in cab.items():
            self.tabela.heading(col, text=texto, anchor="w")
            self.tabela.column(col, width=largura, anchor="w", stretch=esticar)

        for status, cor in COR_STATUS.items():
            self.tabela.tag_configure(status, foreground=cor)
        self.tabela.tag_configure("Concluída", foreground=COR_SUAVE)

        rolagem = ttk.Scrollbar(caixa, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y", pady=10)
        self.tabela.pack(fill="both", expand=True, padx=(10, 0), pady=10)

        self.tabela.bind("<<TreeviewSelect>>", lambda e: self.ao_selecionar())
        self.tabela.bind("<Double-1>", lambda e: self.editar())
        self.tabela.bind("<Return>", lambda e: self.editar())

        self.lbl_vazio = tk.Label(caixa, text="Nenhuma tarefa encontrada",
                                  bg=COR_CARD, fg=COR_SUAVE, font=(FONTE, 12))

    def montar_detalhes(self, pai):
        painel = tk.Frame(pai, bg=COR_CARD, padx=22, pady=18)
        painel.grid(row=0, column=1, sticky="nsew")

        tk.Label(painel, text="DETALHES", bg=COR_CARD, fg=COR_SUAVE,
                 font=(FONTE, 8, "bold")).pack(anchor="w")

        self.d_titulo = tk.Label(painel, text="", bg=COR_CARD, fg=COR_TEXTO,
                                 font=(FONTE, 15, "bold"), wraplength=300,
                                 justify="left")
        self.d_titulo.pack(anchor="w", pady=(6, 8))

        chips = tk.Frame(painel, bg=COR_CARD)
        chips.pack(anchor="w")
        self.chip_prio = tk.Label(chips, font=(FONTE, 9, "bold"), padx=10, pady=3)
        self.chip_status = tk.Label(chips, font=(FONTE, 9, "bold"), padx=10, pady=3)
        self.chip_prio.pack(side="left", padx=(0, 6))
        self.chip_status.pack(side="left")

        self.d_desc = tk.Label(painel, text="", bg=COR_CARD, fg=COR_TEXTO,
                               font=(FONTE, 10), wraplength=300, justify="left")
        self.d_desc.pack(anchor="w", pady=(12, 8))

        self.d_datas = tk.Label(painel, text="", bg=COR_CARD, fg=COR_SUAVE,
                                font=(FONTE, 10), justify="left")
        self.d_datas.pack(anchor="w")

        tk.Label(painel, text="HISTÓRICO", bg=COR_CARD, fg=COR_SUAVE,
                 font=(FONTE, 8, "bold")).pack(anchor="w", pady=(16, 6))

        self.t_hist = tk.Text(painel, height=6, bg=COR_CAMPO, fg=COR_TEXTO,
                              relief=tk.FLAT, font=(FONTE, 9), padx=10, pady=8,
                              wrap="word", state="disabled", cursor="arrow")
        self.t_hist.tag_configure("data", foreground=COR_SUAVE, font=(FONTE, 8))
        self.t_hist.tag_configure("campo", foreground=COR_DESTAQUE,
                                  font=(FONTE, 9, "bold"))
        self.t_hist.pack(fill="both", expand=True)

        acoes = tk.Frame(painel, bg=COR_CARD)
        acoes.pack(fill="x", pady=(12, 0))
        acoes.columnconfigure((0, 1), weight=1, uniform="a")

        self.btn_andamento = criar_botao(acoes, "▶ Iniciar", self.alternar_andamento,
                                         cor="#2c4f73", cor_hover="#386290")
        self.btn_andamento.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 8))
        self.btn_concluir = criar_botao(acoes, "✓ Concluir", self.alternar_conclusao,
                                        cor="#2f6b57", cor_hover="#3a8269")
        self.btn_concluir.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 8))
        criar_botao(acoes, "Editar", self.editar).grid(
            row=1, column=0, sticky="ew", padx=(0, 4))
        criar_botao(acoes, "Remover", self.remover, cor="#7a3a4a",
                    cor_hover="#94475a").grid(row=1, column=1, sticky="ew", padx=(4, 0))

    # ---------- atualização da tela ----------

    def atualizar(self):
        self._atualizando = True

        self.tabela.delete(*self.tabela.get_children())

        tarefas = self.manager.filtrar_tarefas(
            self.filtro, self.c_prio.get(), self.var_busca.get()
        )
        tarefas = self.manager.ordenar_tarefas(tarefas, self.c_ordem.get())

        for t in tarefas:
            status = t.obter_status()
            self.tabela.insert(
                "", "end", iid=str(t.id),
                values=(t.id,
                        t.titulo,
                        f"{ICONE_PRIORIDADE[t.prioridade]} {ROTULO_PRIORIDADE[t.prioridade]}",
                        t.prazo.strftime("%d/%m/%Y"),
                        status),
                tags=(status,)
            )

        if tarefas:
            self.lbl_vazio.place_forget()
        else:
            self.lbl_vazio.place(relx=0.5, rely=0.5, anchor="center")

        if self.selecionada is not None and self.tabela.exists(str(self.selecionada)):
            self.tabela.selection_set(str(self.selecionada))
            self.tabela.see(str(self.selecionada))
        else:
            self.selecionada = None

        self._atualizando = False
        self.mostrar_detalhes(self.manager.buscar_tarefa(self.selecionada))

        # estatísticas
        est = self.manager.estatisticas()
        for chave, label in self.cards.items():
            label.config(text=est[chave])

        total, concluidas = est["Total"], est["Concluída"]
        pct = (concluidas / total * 100) if total else 0
        self.barra.definir(pct)
        self.lbl_prog.config(
            text=f"Progresso geral  •  {pct:.0f}%  ({concluidas} de {total} concluídas)")

        # cabeçalho e menu
        nome = next(r for r, s, _ in FILTROS_MENU if s == self.filtro)
        self.lbl_titulo.config(text="Todas as tarefas" if self.filtro == "Todas"
                               else f"Tarefas: {nome.lower()}")
        self.lbl_sub.config(text=datetime.now().strftime("Hoje é %d/%m/%Y"))

        for status, (botao, rotulo, icone) in self.botoes_menu.items():
            n = est["Total"] if status == "Todas" else est[status]
            ativo = status == self.filtro
            botao.config(text=f"  {icone}   {rotulo}   ({n})",
                         bg=COR_HOVER if ativo else COR_MENU,
                         fg="white" if ativo else COR_TEXTO)

    def mostrar_detalhes(self, t):
        self.t_hist.config(state="normal")
        self.t_hist.delete("1.0", "end")

        if t is None:
            self.d_titulo.config(text="Selecione uma tarefa")
            self.d_desc.config(text="Clique em uma linha da lista para ver os detalhes.",
                               fg=COR_SUAVE)
            self.d_datas.config(text="")
            self.chip_prio.pack_forget()
            self.chip_status.pack_forget()
            self.btn_andamento.config(text="▶ Iniciar")
            self.btn_concluir.config(text="✓ Concluir")
            self.t_hist.config(state="disabled")
            return

        status = t.obter_status()
        self.d_titulo.config(text=t.titulo)
        self.d_desc.config(text=t.descricao, fg=COR_TEXTO)

        self.chip_prio.config(text=f"{ICONE_PRIORIDADE[t.prioridade]} {ROTULO_PRIORIDADE[t.prioridade]}",
                              bg=COR_PRIORIDADE[t.prioridade], fg="#14151f")
        self.chip_status.config(text=status, bg=COR_STATUS[status], fg="#14151f")
        self.chip_prio.pack(side="left", padx=(0, 6))
        self.chip_status.pack(side="left")

        self.d_datas.config(
            text=f"Criada em  {t.data_criacao:%d/%m/%Y}\n"
                 f"Prazo  {t.prazo:%d/%m/%Y}  ({self._texto_prazo(t)})")

        self.btn_andamento.config(text="⏸ Pausar" if t.iniciada else "▶ Iniciar")
        self.btn_concluir.config(text="↺ Reabrir" if t.concluida else "✓ Concluir")

        for item in reversed(t.historico):
            self.t_hist.insert("end", f"{item['Data']}\n", "data")
            self.t_hist.insert("end", f"{item['Campo']}: ", "campo")
            if item["Campo"] == "Criação":
                self.t_hist.insert("end", f"{item['Valor novo']}\n\n")
            else:
                self.t_hist.insert(
                    "end", f"{self._resumir(item['Valor antigo'])} → "
                           f"{self._resumir(item['Valor novo'])}\n\n")
        self.t_hist.config(state="disabled")

    @staticmethod
    def _resumir(texto, limite=40):
        texto = str(texto).replace("\n", " ")
        return texto if len(texto) <= limite else texto[:limite - 1] + "…"

    @staticmethod
    def _texto_prazo(t):
        if t.concluida:
            return "concluída"
        dias = (t.prazo - date.today()).days
        if dias < 0:
            return f"atrasada há {-dias} dia{'s' if dias != -1 else ''}"
        if dias == 0:
            return "vence hoje"
        return f"faltam {dias} dia{'s' if dias != 1 else ''}"

    def _tick(self):
        """Reavalia status (ex.: virou 'Atrasada') a cada minuto."""
        self.atualizar()
        self.root.after(60000, self._tick)

    # ---------- feedback ----------

    def toast(self, mensagem, cor=COR_VERDE):
        if self._toast is not None:
            self._toast.destroy()
        if self._toast_job:
            self.root.after_cancel(self._toast_job)

        self._toast = tk.Label(self.root, text=mensagem, bg=cor, fg="#14151f",
                               font=(FONTE, 10, "bold"), padx=18, pady=10)
        self._toast.place(relx=1.0, rely=1.0, x=-28, y=-28, anchor="se")
        self._toast_job = self.root.after(2600, self._fechar_toast)

    def _fechar_toast(self):
        if self._toast is not None:
            self._toast.destroy()
            self._toast = None
        self._toast_job = None

    # ---------- eventos e ações ----------

    def mudar_filtro(self, status):
        self.filtro = status
        self.atualizar()

    def ao_selecionar(self):
        if self._atualizando:
            return
        sel = self.tabela.selection()
        self.selecionada = int(sel[0]) if sel else None
        self.mostrar_detalhes(self.manager.buscar_tarefa(self.selecionada))

    def exigir_selecao(self):
        if self.selecionada is None:
            self.toast("Selecione uma tarefa primeiro.", COR_AMARELO)
            return None
        return self.manager.buscar_tarefa(self.selecionada)

    def nova(self):
        DialogoTarefa(self.root, ao_salvar=self.gravar)

    def editar(self):
        tarefa = self.exigir_selecao()
        if tarefa:
            DialogoTarefa(self.root, tarefa=tarefa, ao_salvar=self.gravar)

    def gravar(self, dados, existente):
        titulo, descricao, prioridade, prazo = dados

        if existente:
            mudou = self.manager.editar_tarefa(existente.id, titulo, descricao,
                                               prioridade, prazo)
            mensagem = "Tarefa atualizada!" if mudou else "Nenhuma alteração feita."
        else:
            nova = self.manager.adicionar_tarefa(titulo, descricao, prioridade, prazo)
            self.selecionada = nova.id
            mensagem = "Tarefa criada!"

        self.manager.salvar()
        self.atualizar()
        self.toast(mensagem)

    def _executar(self, funcao, mensagem=None):
        try:
            resultado = funcao()
            self.manager.salvar()
        except ValueError as erro:
            self.toast(str(erro), COR_VERMELHO)
            return
        self.atualizar()
        if mensagem:
            self.toast(mensagem.format(resultado))

    def alternar_andamento(self):
        tarefa = self.exigir_selecao()
        if tarefa:
            self._executar(lambda: self.manager.alternar_andamento(tarefa.id),
                           "Status: {}")

    def alternar_conclusao(self):
        tarefa = self.exigir_selecao()
        if tarefa:
            self._executar(lambda: self.manager.alternar_conclusao(tarefa.id),
                           "Status: {}")

    def remover(self):
        tarefa = self.exigir_selecao()
        if not tarefa:
            return
        if messagebox.askyesno("Remover tarefa",
                               f"Tem certeza que deseja remover \"{tarefa.titulo}\"?"):
            self.selecionada = None
            self._executar(lambda: self.manager.remover_tarefa(tarefa.id),
                           "Tarefa removida.")


# ==========================================
# EXECUÇÃO
# ==========================================

if __name__ == "__main__":
    janela = tk.Tk()
    App(janela)
    janela.mainloop()