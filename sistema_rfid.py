#!/usr/bin/env python3
"""
Sistema de Controle de Acesso - Sala de Segurança
Estúdio de Games | Projeto NDA
"""

import sqlite3
import time
import signal
import sys
from datetime import datetime

# ─── Importação condicional do hardware ──────────────────────────────────────
# Se não estiver na Raspberry Pi, usa simulação
try:
    import RPi.GPIO as GPIO
    from mfrc522 import SimpleMFRC522
    HARDWARE_DISPONIVEL = True
except (ImportError, RuntimeError):
    HARDWARE_DISPONIVEL = False
    print("[MODO SIMULAÇÃO] Hardware não detectado. Rodando em modo de teste.")

# ─── Configuração dos pinos GPIO ─────────────────────────────────────────────
LED_VERDE  = 11   # pino físico / BCM 17
LED_VERMELHO = 13 # pino físico / BCM 27

# ─── Banco de dados ──────────────────────────────────────────────────────────
DB_PATH = "sala_seguranca.db"


def inicializar_banco():
    """Cria as tabelas se não existirem."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Colaboradores cadastrados
    c.execute("""
        CREATE TABLE IF NOT EXISTS colaboradores (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            tag_id      TEXT UNIQUE NOT NULL,
            nome        TEXT NOT NULL,
            autorizado  INTEGER NOT NULL DEFAULT 0  -- 1=sim, 0=não
        )
    """)

    # Registro de entradas/saídas
    c.execute("""
        CREATE TABLE IF NOT EXISTS registros (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            colaborador_id  INTEGER NOT NULL,
            tipo            TEXT NOT NULL,   -- 'entrada' ou 'saida'
            timestamp       TEXT NOT NULL,
            FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
        )
    """)

    # Tentativas de invasão (tag desconhecida)
    c.execute("""
        CREATE TABLE IF NOT EXISTS tentativas_invasao (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            tag_id    TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    # Tentativas de não-autorizados (tag conhecida mas sem permissão)
    c.execute("""
        CREATE TABLE IF NOT EXISTS tentativas_nao_autorizadas (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            colaborador_id  INTEGER NOT NULL,
            timestamp       TEXT NOT NULL,
            FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
        )
    """)

    conn.commit()
    conn.close()


# ─── Helpers de banco ────────────────────────────────────────────────────────

def buscar_colaborador(tag_id: str):
    """Retorna (id, nome, autorizado) ou None."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, nome, autorizado FROM colaboradores WHERE tag_id = ?", (tag_id,))
    resultado = c.fetchone()
    conn.close()
    return resultado


def ultimo_registro_hoje(colaborador_id: int):
    """Retorna o último registro do colaborador no dia atual, ou None."""
    hoje = datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT tipo FROM registros
        WHERE colaborador_id = ?
          AND timestamp LIKE ?
        ORDER BY id DESC LIMIT 1
    """, (colaborador_id, f"{hoje}%"))
    resultado = c.fetchone()
    conn.close()
    return resultado[0] if resultado else None


def registrar_evento(colaborador_id: int, tipo: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO registros (colaborador_id, tipo, timestamp) VALUES (?,?,?)",
              (colaborador_id, tipo, ts))
    conn.commit()
    conn.close()


def registrar_nao_autorizado(colaborador_id: int):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO tentativas_nao_autorizadas (colaborador_id, timestamp) VALUES (?,?)",
              (colaborador_id, ts))
    conn.commit()
    conn.close()


def registrar_invasao(tag_id: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO tentativas_invasao (tag_id, timestamp) VALUES (?,?)",
              (tag_id, ts))
    conn.commit()
    conn.close()


# ─── GPIO ────────────────────────────────────────────────────────────────────

def setup_gpio():
    if not HARDWARE_DISPONIVEL:
        return
    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(LED_VERDE, GPIO.OUT)
    GPIO.setup(LED_VERMELHO, GPIO.OUT)
    GPIO.output(LED_VERDE, GPIO.LOW)
    GPIO.output(LED_VERMELHO, GPIO.LOW)


def led_verde(segundos=5):
    if HARDWARE_DISPONIVEL:
        GPIO.output(LED_VERDE, GPIO.HIGH)
        time.sleep(segundos)
        GPIO.output(LED_VERDE, GPIO.LOW)
    else:
        print(f"  [LED VERDE] aceso por {segundos}s")
        time.sleep(segundos)


def led_vermelho(segundos=5):
    if HARDWARE_DISPONIVEL:
        GPIO.output(LED_VERMELHO, GPIO.HIGH)
        time.sleep(segundos)
        GPIO.output(LED_VERMELHO, GPIO.LOW)
    else:
        print(f"  [LED VERMELHO] aceso por {segundos}s")
        time.sleep(segundos)


def piscar_vermelho(vezes=10, intervalo=0.3):
    if HARDWARE_DISPONIVEL:
        for _ in range(vezes):
            GPIO.output(LED_VERMELHO, GPIO.HIGH)
            time.sleep(intervalo)
            GPIO.output(LED_VERMELHO, GPIO.LOW)
            time.sleep(intervalo)
    else:
        print(f"  [LED VERMELHO] {vezes} piscadas")
        time.sleep(vezes * intervalo * 2)


# ─── Relatório final ─────────────────────────────────────────────────────────

def gerar_relatorio():
    print("\n" + "═"*55)
    print("          RELATÓRIO FINAL DE ACESSO")
    print("═"*55)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Tempo de cada colaborador autorizado na sala
    c.execute("SELECT id, nome FROM colaboradores WHERE autorizado = 1")
    colaboradores = c.fetchall()

    print("\n📋 TEMPO DE PERMANÊNCIA NA SALA:")
    for col_id, nome in colaboradores:
        c.execute("""
            SELECT tipo, timestamp FROM registros
            WHERE colaborador_id = ?
            ORDER BY id ASC
        """, (col_id,))
        registros = c.fetchall()

        tempo_total = 0.0
        entrada_pendente = None
        for tipo, ts_str in registros:
            ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
            if tipo == "entrada":
                entrada_pendente = ts
            elif tipo == "saida" and entrada_pendente:
                delta = (ts - entrada_pendente).total_seconds() / 3600
                tempo_total += delta
                entrada_pendente = None

        # Se ainda está dentro (sem saída registrada)
        if entrada_pendente:
            delta = (datetime.now() - entrada_pendente).total_seconds() / 3600
            tempo_total += delta

        horas = int(tempo_total)
        minutos = int((tempo_total - horas) * 60)
        print(f"  • {nome}: {horas}h {minutos:02d}min")

    # Tentativas de não autorizados
    print("\n⚠️  TENTATIVAS DE COLABORADORES NÃO AUTORIZADOS:")
    c.execute("""
        SELECT col.nome, COUNT(*) as qtd
        FROM tentativas_nao_autorizadas tna
        JOIN colaboradores col ON col.id = tna.colaborador_id
        GROUP BY tna.colaborador_id
        ORDER BY qtd DESC
    """)
    nao_autorizados = c.fetchall()
    if nao_autorizados:
        for nome, qtd in nao_autorizados:
            print(f"  • {nome}: {qtd} tentativa(s)")
    else:
        print("  Nenhuma.")

    # Tentativas de invasão
    c.execute("SELECT COUNT(*) FROM tentativas_invasao")
    total_invasoes = c.fetchone()[0]
    print(f"\n🚨 TENTATIVAS DE INVASÃO (tag desconhecida): {total_invasoes}")

    conn.close()
    print("\n" + "═"*55)


# ─── Lógica principal ────────────────────────────────────────────────────────

def processar_tag(tag_id: str):
    tag_id = str(tag_id).strip()
    colaborador = buscar_colaborador(tag_id)

    if colaborador is None:
        # Tag desconhecida — possível invasão
        print("\n🚨 Identificação não encontrada!")
        registrar_invasao(tag_id)
        piscar_vermelho(10)
        return

    col_id, nome, autorizado = colaborador

    if not autorizado:
        # Colaborador cadastrado mas sem acesso
        print(f"\n❌ Você não tem acesso a este projeto, {nome}")
        registrar_nao_autorizado(col_id)
        led_vermelho(5)
        return

    # Colaborador autorizado — detectar entrada ou saída
    ultimo = ultimo_registro_hoje(col_id)

    if ultimo == "entrada":
        # Está dentro → registrar saída
        registrar_evento(col_id, "saida")
        print(f"\n👋 Até logo, {nome}! Saída registrada.")
        led_verde(5)
    else:
        # Não entrou hoje ainda OU último registro foi saída → nova entrada
        primeira_vez = (ultimo is None)
        registrar_evento(col_id, "entrada")
        if primeira_vez:
            print(f"\n✅ Bem-vindo, {nome}!")
        else:
            print(f"\n✅ Bem-vindo de volta, {nome}!")
        led_verde(5)


def loop_simulacao():
    """Loop interativo para testar sem hardware RFID."""
    print("\n[SIMULAÇÃO] Digite o ID da tag (ou 'sair' para encerrar):")
    while True:
        tag = input("  Tag ID: ").strip()
        if tag.lower() == "sair":
            raise KeyboardInterrupt
        if tag:
            processar_tag(tag)


def loop_rfid():
    """Loop real com leitor RFID."""
    reader = SimpleMFRC522()
    print("\n[AGUARDANDO] Aproxime o crachá do leitor...")
    while True:
        tag_id, _ = reader.read()
        processar_tag(str(tag_id))
        time.sleep(1)  # debounce


def handler_saida(sig, frame):
    raise KeyboardInterrupt


# ─── Entry point ─────────────────────────────────────────────────────────────

def main():
    inicializar_banco()
    setup_gpio()
    signal.signal(signal.SIGINT, handler_saida)
    signal.signal(signal.SIGTERM, handler_saida)

    print("╔══════════════════════════════════════════════╗")
    print("║   SISTEMA DE ACESSO - SALA SEGURA NDA        ║")
    print("║   Estúdio de Games | Pressione Ctrl+C sair   ║")
    print("╚══════════════════════════════════════════════╝")

    try:
        if HARDWARE_DISPONIVEL:
            loop_rfid()
        else:
            loop_simulacao()
    except KeyboardInterrupt:
        pass
    finally:
        gerar_relatorio()
        if HARDWARE_DISPONIVEL:
            GPIO.cleanup()
        print("\nSistema encerrado.\n")


if __name__ == "__main__":
    main()
