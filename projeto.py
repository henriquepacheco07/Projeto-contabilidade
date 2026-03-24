import os
import sqlite3
import csv
from datetime import datetime
from typing import Optional
from decimal import Decimal, InvalidOperation


DB_PATH = os.path.join("data", "contabilidade.db")
DATE_FORMAT = "%d/%m/%Y %H:%M"


def formatar_moeda(valor: Decimal) -> str:
    """Formata valor para o padrão brasileiro."""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def parse_moeda(entrada: str) -> Optional[Decimal]:
    """Converte string monetária para Decimal."""
    try:
        valor_limpo = entrada.replace("R$", "").replace(".", "").replace(",", ".").strip()
        return Decimal(valor_limpo)
    except (InvalidOperation, ValueError):
        return None


def validar_entrada(mensagem: str, tipo: type = str, permitir_vazio: bool = False) -> Optional[str]:
    """Valida entrada do usuário."""
    while True:
        entrada = input(mensagem).strip()
        
        if not entrada:
            if permitir_vazio:
                return None
            print("❌ Este campo é obrigatório.")
            continue
        
        if tipo == float or tipo == Decimal:
            try:
                float(entrada)
                return entrada
            except ValueError:
                print("❌ Valor inválido. Digite um número.")
        
        elif tipo == int:
            try:
                int(entrada)
                return entrada
            except ValueError:
                print("❌ Número inválido.")
        

class Transacao:
    """Representa uma transação financeira."""
    
    TIPOS = ["receita", "despesa"]
    
    def __init__(
        self,
        id: Optional[int],
        tipo: str,
        descricao: str,
        valor: Decimal,
        categoria: str,
        data: datetime,
        observacoes: Optional[str] = None
    ):
        self.id = id
        self.tipo = tipo
        self.descricao = descricao
        self.valor = abs(valor)  # Sempre positivo
        self.categoria = categoria
        self.data = data
        self.observacoes = observacoes
    
    def to_dict(self) -> dict:
        """Converte para dicionário."""
        return {
            "id": self.id,
            "tipo": self.tipo,
            "descricao": self.descricao,
            "valor": float(self.valor),
            "categoria": self.categoria,
            "data": self.data.strftime(DATE_FORMAT),
            "observacoes": self.observacoes
        }
    
    def __repr__(self) -> str:
        sinal = "+" if self.tipo == "receita" else "-"
        return f"[{self.tipo.upper()}] {self.descricao} | {sinal}{formatar_moeda(self.valor)}"

class TransacaoRepository:
    """Gerencia operações de banco de dados."""
    
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.cursor = conn.cursor()
        self.criar_tabelas()
        self._inserir_categorias_padrao()
    
    def criar_tabelas(self):
        """Cria as tabelas do banco."""
        
        # Tabela de transações
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS transacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT NOT NULL CHECK(tipo IN ('receita', 'despesa')),
                descricao TEXT NOT NULL,
                valor_cents INTEGER NOT NULL,
                categoria TEXT NOT NULL,
                data TEXT NOT NULL,
                observacoes TEXT,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            )
        """)
        
        # Tabela de categorias
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE,
                tipo TEXT NOT NULL CHECK(tipo IN ('receita', 'despesa'))
            )
        """)
        
        # Tabela de metas orçamentárias
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS metas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                categoria TEXT NOT NULL,
                valor_limite_cents INTEGER NOT NULL,
                mes INTEGER NOT NULL,
                ano INTEGER NOT NULL,
                UNIQUE(categoria, mes, ano)
            )
        """)
        
        self.conn.commit()
    
    def _inserir_categorias_padrao(self):
        """Insere categorias padrão se não existirem."""
        categorias_receita = [
            ("Salário", "receita"),
            ("Freelance", "receita"),
            ("Investimentos", "receita"),
            ("Vendas", "receita"),
            ("Outros Rendimentos", "receita")
        ]
        
        categorias_despesa = [
            ("Alimentação", "despesa"),
            ("Transporte", "despesa"),
            ("Moradia", "despesa"),
            ("Saúde", "despesa"),
            ("Educação", "despesa"),
            ("Lazer", "despesa"),
            ("Compras", "despesa"),
            ("Serviços", "despesa"),
            ("Outros Gastos", "despesa")
        ]
        
        for nome, tipo in categorias_receita + categorias_despesa:
            self.cursor.execute("""
                INSERT OR IGNORE INTO categorias (nome, tipo)
                VALUES (?, ?)
            """, (nome, tipo))
        
        self.conn.commit()
    
    def salvar_transacao(self, transacao: Transacao) -> int:
        """Salva uma transação e retorna o ID."""
        valor_cents = int(transacao.valor * 100)
        
        self.cursor.execute("""
            INSERT INTO transacoes (tipo, descricao, valor_cents, categoria, data, observacoes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            transacao.tipo,
            transacao.descricao,
            valor_cents,
            transacao.categoria,
            transacao.data.strftime(DATE_FORMAT),
            transacao.observacoes
        ))
        
        self.conn.commit()
        return self.cursor.lastrowid
    
    def listar_transacoes(
        self,
        tipo: Optional[str] = None,
        categoria: Optional[str] = None,
        data_inicio: Optional[datetime] = None,
        data_fim: Optional[datetime] = None,
        limite: int = 100
    ) -> list[Transacao]:
        """Lista transações com filtros."""
        
        query = "SELECT id, tipo, descricao, valor_cents, categoria, data, observacoes FROM transacoes WHERE 1=1"
        params = []
        
        if tipo:
            query += " AND tipo = ?"
            params.append(tipo)
        
        if categoria:
            query += " AND categoria = ?"
            params.append(categoria)
        
        if data_inicio:
            query += " AND datetime(data) >= datetime(?)"
            params.append(data_inicio.strftime(DATE_FORMAT))
        
        if data_fim:
            query += " AND datetime(data) <= datetime(?)"
            params.append(data_fim.strftime(DATE_FORMAT))
        
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limite)
        
        self.cursor.execute(query, params)
        
        transacoes = []
        for row in self.cursor.fetchall():
            transacoes.append(Transacao(
                id=row[0],
                tipo=row[1],
                descricao=row[2],
                valor=Decimal(row[3]) / 100,
                categoria=row[4],
                data=datetime.strptime(row[5], DATE_FORMAT),
                observacoes=row[6]
            ))
        
        return transacoes
    
    def obter_saldo(self, data_inicio: Optional[datetime] = None, data_fim: Optional[datetime] = None) -> dict:
        """Obtém o saldo financeiro."""
        
        query = """
            SELECT 
                COALESCE(SUM(CASE WHEN tipo='receita' THEN valor_cents ELSE 0 END), 0) as receitas,
                COALESCE(SUM(CASE WHEN tipo='despesa' THEN valor_cents ELSE 0 END), 0) as despesas
            FROM transacoes
        """
        params = []
        
        if data_inicio or data_fim:
            query += " WHERE 1=1"
            if data_inicio:
                query += " AND datetime(data) >= datetime(?)"
                params.append(data_inicio.strftime(DATE_FORMAT))
            if data_fim:
                query += " AND datetime(data) <= datetime(?)"
                params.append(data_fim.strftime(DATE_FORMAT))
        
        self.cursor.execute(query, params)
        receitas_cents, despesas_cents = self.cursor.fetchone()
        
        return {
            "receitas": Decimal(receitas_cents) / 100,
            "despesas": Decimal(despesas_cents) / 100,
            "saldo": Decimal(receitas_cents - despesas_cents) / 100
        }
    
    def obter_total_por_categoria(self, tipo: str) -> dict:
        """Obtém total agrupado por categoria."""
        
        self.cursor.execute("""
            SELECT categoria, SUM(valor_cents) as total
            FROM transacoes
            WHERE tipo = ?
            GROUP BY categoria
            ORDER BY total DESC
        """, (tipo,))
        
        return {row[0]: Decimal(row[1]) / 100 for row in self.cursor.fetchall()}
    
    def obter_categorias(self, tipo: Optional[str] = None) -> list[str]:
        """Lista categorias disponíveis."""
        
        if tipo:
            self.cursor.execute("SELECT nome FROM categorias WHERE tipo = ?", (tipo,))
        else:
            self.cursor.execute("SELECT nome FROM categorias")
        
        return [row[0] for row in self.cursor.fetchall()]
    
    def excluir_transacao(self, transacao_id: int) -> bool:
        """Exclui uma transação pelo ID."""
        
        self.cursor.execute("DELETE FROM transacoes WHERE id = ?", (transacao_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0
    
    def exportar_csv(self, transacoes: list[Transacao], caminho: str):
        """Exporta transações para CSV."""
        
        with open(caminho, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "tipo", "descricao", "valor", "categoria", "data", "observacoes"])
            writer.writeheader()
            for t in transacoes:
                writer.writerow(t.to_dict())
    
    def obter_transacao_por_id(self, transacao_id: int) -> Optional[Transacao]:
        """Obtém uma transação pelo ID."""
        
        self.cursor.execute("""
            SELECT id, tipo, descricao, valor_cents, categoria, data, observacoes
            FROM transacoes WHERE id = ?
        """, (transacao_id,))
        
        row = self.cursor.fetchone()
        if row:
            return Transacao(
                id=row[0],
                tipo=row[1],
                descricao=row[2],
                valor=Decimal(row[3]) / 100,
                categoria=row[4],
                data=datetime.strptime(row[5], DATE_FORMAT),
                observacoes=row[6]
            )
        return None

class ServicoContabilidade:
    """Serviço principal de contabilidade."""
    
    def __init__(self):
        os.makedirs("data", exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        self.repo = TransacaoRepository(conn)
    
    def adicionar_receita(
        self,
        descricao: str,
        valor: Decimal,
        categoria: str,
        data: Optional[datetime] = None,
        observacoes: Optional[str] = None
    ) -> Transacao:
        """Adiciona uma receita."""
        
        transacao = Transacao(
            id=None,
            tipo="receita",
            descricao=descricao,
            valor=valor,
            categoria=categoria,
            data=data or datetime.now(),
            observacoes=observacoes
        )
        
        self.repo.salvar_transacao(transacao)
        return transacao
    
    def adicionar_despesa(
        self,
        descricao: str,
        valor: Decimal,
        categoria: str,
        data: Optional[datetime] = None,
        observacoes: Optional[str] = None
    ) -> Transacao:
        """Adiciona uma despesa."""
        
        transacao = Transacao(
            id=None,
            tipo="despesa",
            descricao=descricao,
            valor=valor,
            categoria=categoria,
            data=data or datetime.now(),
            observacoes=observacoes
        )
        
        self.repo.salvar_transacao(transacao)
        return transacao
    
    def ver_saldo(self, data_inicio: Optional[datetime] = None, data_fim: Optional[datetime] = None) -> dict:
        """Retorna o saldo atual."""
        return self.repo.obter_saldo(data_inicio, data_fim)
    
    def relatorio_transacoes(
        self,
        tipo: Optional[str] = None,
        categoria: Optional[str] = None,
        limite: int = 50
    ) -> list[Transacao]:
        """Gera relatório de transações."""
        return self.repo.listar_transacoes(tipo=tipo, categoria=categoria, limite=limite)
    
    def relatorio_categorias(self, tipo: str) -> dict:
        """Gera relatório por categoria."""
        return self.repo.obter_total_por_categoria(tipo)
    
    def excluir_transacao(self, transacao_id: int) -> bool:
        """Exclui uma transação."""
        return self.repo.excluir_transacao(transacao_id)
    
    def exportar_dados(self, caminho: str = "export.csv"):
        """Exporta todos os dados para CSV."""
        transacoes = self.repo.listar_transacoes(limite=10000)
        self.repo.exportar_csv(transacoes, caminho)
        return len(transacoes)
    
    def obter_categorias(self, tipo: Optional[str] = None) -> list[str]:
        """Retorna lista de categorias."""
        return self.repo.obter_categorias(tipo)

class InterfaceUsuario:
    """Interface interativa do sistema."""
    
    def __init__(self):
        self.servico = ServicoContabilidade()
    
    def limpar_tela(self):
        """Limpa a tela do terminal."""
        os.system("cls" if os.name == "nt" else "clear")
    
    def pausar(self):
        """Pausa até o usuário pressionar Enter."""
        input("\nPressione ENTER para continuar...")
    
    def menu_principal(self):
        """Exibe o menu principal."""
        self.limpar_tela()
        print("""
╔══════════════════════════════════════════════════════════╗
║           💰 SISTEMA DE CONTABILIDADE 💰                 ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║   📊  RELATÓRIOS E VISÃO GERAL                          ║
║   ├── 1. Ver Saldo Atual                                ║
║   ├── 2. Ver Relatório de Transações                    ║
║   ├── 3. Relatório por Categoria                        ║
║   └── 4. Exportar Dados (CSV)                           ║
║                                                          ║
║   💵  RECEITAS                                           ║
║   ├── 5. Adicionar Receita                              ║
║   └── 6. Listar Receitas                                ║
║                                                          ║
║   💸  DESPESAS                                           ║
║   ├── 7. Adicionar Despesa                              ║
║   └── 8. Listar Despesas                                ║
║                                                          ║
║   ⚙️  CONFIGURAÇÕES                                      ║
║   ├── 9. Excluir Transação                              ║
║   └── 0. Sair                                           ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
""")
    
    def executar(self):
        """Executa o loop principal."""
        
        while True:
            self.menu_principal()
            escolha = input("👉 Escolha uma opção: ").strip()
            
            opcoes = {
                "1": self.opcao_ver_saldo,
                "2": self.opcao_relatorio_transacoes,
                "3": self.opcao_relatorio_categorias,
                "4": self.opcao_exportar_dados,
                "5": self.opcao_adicionar_receita,
                "6": lambda: self.opcao_listar_transacoes("receita"),
                "7": self.opcao_adicionar_despesa,
                "8": lambda: self.opcao_listar_transacoes("despesa"),
                "9": self.opcao_excluir_transacao
            }
            
            