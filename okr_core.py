"""Parte 2 (OKR Core): banco de dados SQLite e cadastro das entidades básicas."""

import sqlite3
import math
from contextlib import contextmanager
from decimal import Decimal, localcontext
from pathlib import Path


class OKRCore:
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.criar_tabelas()

    @contextmanager
    def conectar(self):
        conexao = sqlite3.connect(self.caminho)
        conexao.execute("PRAGMA foreign_keys = ON")
        try:
            yield conexao
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def criar_tabelas(self):
        with self.conectar() as banco:
            banco.executescript("""
                CREATE TABLE IF NOT EXISTS areas (
                    id INTEGER PRIMARY KEY,
                    nome TEXT NOT NULL UNIQUE COLLATE NOCASE
                );
                CREATE TABLE IF NOT EXISTS colaboradores (
                    id INTEGER PRIMARY KEY,
                    nome TEXT NOT NULL,
                    area_id INTEGER NOT NULL REFERENCES areas(id)
                );
                CREATE TABLE IF NOT EXISTS ciclos (
                    id INTEGER PRIMARY KEY,
                    ano INTEGER NOT NULL CHECK (ano >= 2000),
                    trimestre INTEGER NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
                    UNIQUE (ano, trimestre)
                );
                CREATE TABLE IF NOT EXISTS objetivos (
                    id INTEGER PRIMARY KEY,
                    titulo TEXT NOT NULL,
                    area_id INTEGER NOT NULL REFERENCES areas(id),
                    ciclo_id INTEGER NOT NULL REFERENCES ciclos(id),
                    responsavel_id INTEGER REFERENCES colaboradores(id)
                );
                CREATE TABLE IF NOT EXISTS krs (
                    id INTEGER PRIMARY KEY,
                    descricao TEXT NOT NULL,
                    objetivo_id INTEGER NOT NULL REFERENCES objetivos(id),
                    valor_inicial REAL NOT NULL,
                    meta REAL NOT NULL,
                    unidade TEXT NOT NULL,
                    direcao TEXT NOT NULL CHECK (direcao IN ('aumentar', 'diminuir')),
                    responsavel_id INTEGER REFERENCES colaboradores(id)
                );
                CREATE TABLE IF NOT EXISTS checkins (
                    id INTEGER PRIMARY KEY,
                    kr_id INTEGER NOT NULL REFERENCES krs(id),
                    ano INTEGER NOT NULL CHECK (ano BETWEEN 2000 AND 2100),
                    mes INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
                    valor_realizado REAL NOT NULL,
                    observacao TEXT,
                    data_registro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE (kr_id, ano, mes)
                );
            """)

    @staticmethod
    def texto_valido(valor):
        valor = valor.strip()
        if not valor:
            raise ValueError("O texto não pode estar vazio.")
        return valor

    def cadastrar_area(self, nome):
        nome = self.texto_valido(nome).upper()
        with self.conectar() as banco:
            cursor = banco.execute("INSERT INTO areas (nome) VALUES (?)", (nome,))
            return cursor.lastrowid

    def cadastrar_colaborador(self, nome, area_id):
        nome = self.texto_valido(nome)
        with self.conectar() as banco:
            cursor = banco.execute(
                "INSERT INTO colaboradores (nome, area_id) VALUES (?, ?)",
                (nome, area_id),
            )
            return cursor.lastrowid

    def cadastrar_ciclo(self, ano, trimestre):
        if not (2000 <= ano <= 2100) or trimestre not in (1, 2, 3, 4):
            raise ValueError("Ano ou trimestre inválido.")
        with self.conectar() as banco:
            cursor = banco.execute(
                "INSERT INTO ciclos (ano, trimestre) VALUES (?, ?)",
                (ano, trimestre),
            )
            return cursor.lastrowid

    def cadastrar_objetivo(self, titulo, area_id, ciclo_id, responsavel_id=None):
        titulo = self.texto_valido(titulo)
        with self.conectar() as banco:
            banco.execute("BEGIN IMMEDIATE")
            self._validar_responsavel(banco, responsavel_id, area_id)
            cursor = banco.execute(
                "INSERT INTO objetivos (titulo, area_id, ciclo_id, responsavel_id) VALUES (?, ?, ?, ?)",
                (titulo, area_id, ciclo_id, responsavel_id),
            )
            return cursor.lastrowid

    def cadastrar_kr(self, descricao, objetivo_id, inicial, meta, unidade, direcao, responsavel_id=None):
        descricao = self.texto_valido(descricao)
        unidade = self.texto_valido(unidade)
        if direcao not in ("aumentar", "diminuir"):
            raise ValueError("Direção deve ser 'aumentar' ou 'diminuir'.")
        inicial, meta = float(inicial), float(meta)
        if not (math.isfinite(inicial) and math.isfinite(meta)):
            raise ValueError("Valores precisam ser números finitos.")
        if inicial == meta:
            raise ValueError("Meta precisa ser diferente do valor inicial.")
        if direcao == "aumentar" and meta < inicial:
            raise ValueError("Meta deve ser maior que o início para o tipo aumentar.")
        if direcao == "diminuir" and meta > inicial:
            raise ValueError("Meta deve ser menor que o início para o tipo diminuir.")
        with self.conectar() as banco:
            banco.execute("BEGIN IMMEDIATE")
            area = banco.execute("SELECT area_id FROM objetivos WHERE id=?", (objetivo_id,)).fetchone()
            if area is None:
                raise ValueError("Objetivo não encontrado.")
            self._validar_responsavel(banco, responsavel_id, area[0])
            cursor = banco.execute(
                """INSERT INTO krs
                (descricao, objetivo_id, valor_inicial, meta, unidade, direcao, responsavel_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (descricao, objetivo_id, inicial, meta, unidade, direcao, responsavel_id),
            )
            return cursor.lastrowid

    def registrar_checkin(self, kr_id, ano, mes, valor_realizado, observacao=None):
        if (type(ano) is not int or type(mes) is not int
                or not 2000 <= ano <= 2100 or not 1 <= mes <= 12):
            raise ValueError("Ano ou mês inválido.")
        try:
            valor_realizado = float(valor_realizado)
        except (TypeError, ValueError, OverflowError) as erro:
            raise ValueError("O valor realizado precisa ser um número finito.") from erro
        if not math.isfinite(valor_realizado):
            raise ValueError("O valor realizado precisa ser um número finito.")
        if observacao is not None:
            if not isinstance(observacao, str):
                raise ValueError("A observação deve ser um texto.")
            observacao = observacao.strip() or None
        with self.conectar() as banco:
            banco.execute("BEGIN IMMEDIATE")
            ciclo = banco.execute(
                """SELECT c.ano, c.trimestre FROM krs k
                   JOIN objetivos o ON o.id = k.objetivo_id
                   JOIN ciclos c ON c.id = o.ciclo_id WHERE k.id = ?""", (kr_id,)
            ).fetchone()
            if ciclo is None:
                raise ValueError("KR não encontrado.")
            if ano != ciclo[0] or (mes - 1) // 3 + 1 != ciclo[1]:
                raise ValueError("O período deve pertencer ao ciclo do KR.")
            cursor = banco.execute(
                """INSERT INTO checkins (kr_id, ano, mes, valor_realizado, observacao)
                   VALUES (?, ?, ?, ?, ?)""",
                (kr_id, ano, mes, valor_realizado, observacao),
            )
            return cursor.lastrowid

    def historico_checkins(self, kr_id):
        with self.conectar() as banco:
            banco.row_factory = sqlite3.Row
            kr = banco.execute("SELECT * FROM krs WHERE id = ?", (kr_id,)).fetchone()
            if kr is None:
                raise ValueError("KR não encontrado.")
            historico = []
            for linha in banco.execute(
                "SELECT * FROM checkins WHERE kr_id = ? ORDER BY ano, mes", (kr_id,)
            ):
                registro = dict(linha)
                registro["progresso"] = self.calcular_progresso(
                    kr["valor_inicial"], kr["meta"], registro["valor_realizado"]
                )
                historico.append(registro)
            return historico

    @staticmethod
    def calcular_progresso(inicial, meta, realizado):
        """Percentual relativo à linha de base, sem limitar regressão ou superação."""
        # Decimal evita transbordamento intermediário mesmo com floats finitos extremos.
        with localcontext() as contexto:
            contexto.prec = 50
            inicio = Decimal.from_float(float(inicial))
            alvo = Decimal.from_float(float(meta))
            valor = Decimal.from_float(float(realizado))
            return (valor - inicio) / (alvo - inicio) * 100

    def listar(self, tabela):
        # Lista permitida evita montar SQL com um nome de tabela fornecido pelo usuário.
        tabelas = {"areas", "colaboradores", "ciclos", "objetivos", "krs"}
        if tabela not in tabelas:
            raise ValueError("Tabela não permitida.")
        with self.conectar() as banco:
            banco.row_factory = sqlite3.Row
            return [dict(linha) for linha in banco.execute(f"SELECT * FROM {tabela} ORDER BY id")]

    def editar_area(self, id, nome):
        self._atualizar("areas", id, {"nome": self.texto_valido(nome).upper()})

    def editar_colaborador(self, id, nome, area_id):
        with self.conectar() as banco:
            banco.execute("BEGIN IMMEDIATE")
            atual = banco.execute("SELECT area_id FROM colaboradores WHERE id=?", (id,)).fetchone()
            if atual is None:
                raise ValueError("Colaborador não encontrado.")
            if atual[0] != area_id and banco.execute("""SELECT 1 FROM objetivos WHERE responsavel_id=?
                    UNION ALL SELECT 1 FROM krs WHERE responsavel_id=? LIMIT 1""", (id, id)).fetchone():
                raise ValueError("Remova as responsabilidades antes de alterar a área do colaborador.")
            banco.execute("UPDATE colaboradores SET nome=?, area_id=? WHERE id=?",
                          (self.texto_valido(nome), area_id, id))

    @staticmethod
    def _validar_responsavel(banco, responsavel_id, area_id):
        if responsavel_id is None:
            return
        pessoa = banco.execute("SELECT area_id FROM colaboradores WHERE id=?", (responsavel_id,)).fetchone()
        if pessoa is None or pessoa[0] != area_id:
            raise ValueError("Responsável deve ser um colaborador existente da área do objetivo.")

    def editar_objetivo(self, id, titulo, area_id, ciclo_id, responsavel_id=None):
        with self.conectar() as banco:
            banco.execute("BEGIN IMMEDIATE")
            atual = banco.execute("SELECT ciclo_id, area_id FROM objetivos WHERE id=?", (id,)).fetchone()
            if atual is None:
                raise ValueError("Objetivo não encontrado.")
            if (atual[0] != ciclo_id or atual[1] != area_id) and banco.execute(
                "SELECT 1 FROM checkins c JOIN krs k ON k.id=c.kr_id WHERE k.objetivo_id=? LIMIT 1", (id,)
            ).fetchone():
                raise ValueError("Não é possível alterar a área ou o ciclo de objetivo com check-ins.")
            self._validar_responsavel(banco, responsavel_id, area_id)
            if atual[1] != area_id and banco.execute("""SELECT 1 FROM krs k JOIN colaboradores c
                    ON c.id=k.responsavel_id WHERE k.objetivo_id=? AND c.area_id<>? LIMIT 1""",
                    (id, area_id)).fetchone():
                raise ValueError("Os responsáveis dos KRs devem pertencer à nova área.")
            banco.execute("UPDATE objetivos SET titulo=?, area_id=?, ciclo_id=?, responsavel_id=? WHERE id=?",
                          (self.texto_valido(titulo), area_id, ciclo_id, responsavel_id, id))

    def editar_kr(self, id, descricao, objetivo_id, inicial, meta, unidade, direcao, responsavel_id=None):
        descricao, unidade = self.texto_valido(descricao), self.texto_valido(unidade)
        inicial, meta = float(inicial), float(meta)
        if (not math.isfinite(inicial) or not math.isfinite(meta) or direcao not in ("aumentar", "diminuir")
                or (direcao == "aumentar" and meta <= inicial)
                or (direcao == "diminuir" and meta >= inicial)):
            raise ValueError("Linha de base, meta ou direção inválida.")
        with self.conectar() as banco:
            banco.execute("BEGIN IMMEDIATE")
            atual = banco.execute("SELECT objetivo_id, valor_inicial, meta, direcao, unidade FROM krs WHERE id=?", (id,)).fetchone()
            if atual is None:
                raise ValueError("KR não encontrado.")
            if atual != (objetivo_id, inicial, meta, direcao, unidade) and banco.execute(
                "SELECT 1 FROM checkins WHERE kr_id=? LIMIT 1", (id,)
            ).fetchone():
                raise ValueError("Não é possível alterar objetivo, linha de base, meta, direção ou unidade de KR com check-ins.")
            area = banco.execute("SELECT area_id FROM objetivos WHERE id=?", (objetivo_id,)).fetchone()
            if area is None:
                raise ValueError("Objetivo não encontrado.")
            self._validar_responsavel(banco, responsavel_id, area[0])
            banco.execute("""UPDATE krs SET descricao=?, objetivo_id=?, valor_inicial=?, meta=?, unidade=?,
                             direcao=?, responsavel_id=? WHERE id=?""",
                          (descricao, objetivo_id, inicial, meta, unidade, direcao, responsavel_id, id))

    def _atualizar(self, tabela, id, campos):
        with self.conectar() as banco:
            cursor = banco.execute(f"UPDATE {tabela} SET " + ", ".join(f"{c}=?" for c in campos) + " WHERE id=?",
                                   (*campos.values(), id))
            if not cursor.rowcount:
                raise ValueError("Registro não encontrado.")

    def excluir(self, tabela, id):
        if tabela not in {"areas", "colaboradores", "objetivos", "krs"}:
            raise ValueError("Tabela não permitida para exclusão.")
        try:
            with self.conectar() as banco:
                cursor = banco.execute(f"DELETE FROM {tabela} WHERE id=?", (id,))
                if not cursor.rowcount:
                    raise ValueError("Registro não encontrado.")
        except sqlite3.IntegrityError as erro:
            raise ValueError("Exclusão bloqueada: existem registros relacionados.") from erro

    def progresso(self, tabela, id):
        """Média dos KRs com check-in; KRs sem check-in não entram no denominador."""
        if tabela not in {"krs", "objetivos", "areas", "ciclos"}:
            raise ValueError("Tipo de consolidação inválido.")
        with self.conectar() as banco:
            if banco.execute(f"SELECT 1 FROM {tabela} WHERE id=?", (id,)).fetchone() is None:
                raise ValueError("Registro não encontrado.")
            filtro = {"krs": "k.id", "objetivos": "o.id", "areas": "o.area_id", "ciclos": "o.ciclo_id"}[tabela]
            linhas = banco.execute(f"""SELECT k.valor_inicial, k.meta, c.valor_realizado
                FROM krs k JOIN objetivos o ON o.id=k.objetivo_id
                LEFT JOIN checkins c ON c.id=(SELECT id FROM checkins WHERE kr_id=k.id
                                              ORDER BY ano DESC, mes DESC LIMIT 1)
                WHERE {filtro}=?""", (id,)).fetchall()
        valores = [self.calcular_progresso(i, m, v) for i, m, v in linhas if v is not None]
        with localcontext() as contexto:
            contexto.prec = 50
            valor = sum(valores, Decimal(0)) / len(valores) if valores else None
        status = ("sem check-in" if valor is None else "meta superada" if valor > 100 else
                  "meta atingida" if valor == 100 else "em andamento")
        return {"progresso": valor, "status": status, "krs_total": len(linhas),
                "krs_com_checkin": len(valores), "krs_sem_checkin": len(linhas) - len(valores)}
