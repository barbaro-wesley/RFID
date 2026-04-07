#!/usr/bin/env python3
"""
cadastrar_cracha.py — Lê a tag RFID e cadastra o colaborador no banco.
Execute na Raspberry Pi com o leitor conectado.
"""

import sqlite3
from sistema_rfid import inicializar_banco, DB_PATH

# ─── Importação condicional ───────────────────────────────────────────────────
try:
    from mfrc522 import SimpleMFRC522  # type: ignore
    HARDWARE_DISPONIVEL = True
except (ImportError, RuntimeError):
    HARDWARE_DISPONIVEL = False

def listar_colaboradores(c):
    c.execute("SELECT tag_id, nome, autorizado FROM colaboradores ORDER BY nome")
    rows = c.fetchall()
    if not rows:
        print("  (nenhum colaborador cadastrado ainda)")
        return
    print(f"  {'NOME':<20} {'TAG ID':<15} ACESSO")
    print("  " + "─"*45)
    for tag_id, nome, aut in rows:
        status = "✅ Autorizado" if aut else "❌ Bloqueado"
        print(f"  {nome:<20} {tag_id:<15} {status}")

def ler_tag_rfid():
    """Lê a tag pelo leitor RFID real."""
    import RPi.GPIO as GPIO  # type: ignore
    GPIO.setmode(GPIO.BOARD)
    # rpi-lgpio tenta gpio_read antes de alocar o pino — patch para evitar o bug
    _orig_setup = GPIO.setup
    def _setup_patch(channel, direction, pull_up_down=GPIO.PUD_OFF, initial=0):
        _orig_setup(channel, direction, pull_up_down=pull_up_down, initial=initial)
    GPIO.setup = _setup_patch
    reader = SimpleMFRC522()
    print("\n  📡 Aproxime o crachá do leitor...")
    tag_id, _ = reader.read()
    return str(tag_id).strip()

def ler_tag_simulacao():
    """Entrada manual para testar sem hardware."""
    return input("\n  [SIMULAÇÃO] Digite o Tag ID manualmente: ").strip()

def cadastrar():
    inicializar_banco()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    print("\n╔══════════════════════════════════════════════╗")
    print("║      CADASTRO DE CRACHÁS RFID               ║")
    print("║      Sala Segura NDA — Estúdio de Games     ║")
    print("╚══════════════════════════════════════════════╝")

    while True:
        print("\n┌─ MENU ───────────────────────────────────────")
        print("│  1. Cadastrar novo colaborador")
        print("│  2. Alterar acesso de colaborador existente")
        print("│  3. Remover colaborador")
        print("│  4. Listar todos os colaboradores")
        print("│  0. Sair")
        print("└──────────────────────────────────────────────")
        opcao = input("  Opção: ").strip()

        # ── CADASTRAR ──────────────────────────────────────────────────────
        if opcao == "1":
            print("\n[ NOVO COLABORADOR ]")

            # Lê a tag
            try:
                tag_id = ler_tag_rfid() if HARDWARE_DISPONIVEL else ler_tag_simulacao()
            except KeyboardInterrupt:
                print("\n  Cancelado.")
                continue

            if not tag_id:
                print("  ⚠️  Tag inválida, tente novamente.")
                continue

            # Verifica se já existe
            c.execute("SELECT nome FROM colaboradores WHERE tag_id = ?", (tag_id,))
            existente = c.fetchone()
            if existente:
                print(f"  ⚠️  Esta tag já está cadastrada para: {existente[0]}")
                continue

            print(f"  Tag lida: [{tag_id}]")
            nome = input("  Nome do colaborador: ").strip()
            if not nome:
                print("  ⚠️  Nome não pode ser vazio.")
                continue

            acesso = input("  Autorizado a entrar? (s/n): ").strip().lower()
            autorizado = 1 if acesso == "s" else 0

            c.execute(
                "INSERT INTO colaboradores (tag_id, nome, autorizado) VALUES (?,?,?)",
                (tag_id, nome, autorizado)
            )
            conn.commit()
            status = "✅ AUTORIZADO" if autorizado else "❌ BLOQUEADO"
            print(f"\n  ✔ {nome} cadastrado com sucesso! [{status}]")

        # ── ALTERAR ACESSO ─────────────────────────────────────────────────
        elif opcao == "2":
            print("\n[ ALTERAR ACESSO ]")
            listar_colaboradores(c)

            print("\n  Aproxime o crachá para identificar (ou digite o nome):")
            busca = input("  Nome do colaborador: ").strip()
            c.execute("SELECT id, nome, autorizado FROM colaboradores WHERE nome LIKE ?",
                      (f"%{busca}%",))
            resultados = c.fetchall()

            if not resultados:
                print("  ⚠️  Nenhum colaborador encontrado.")
                continue
            if len(resultados) > 1:
                print("  Mais de um resultado, seja mais específico:")
                for row in resultados:
                    print(f"    [{row[0]}] {row[1]}")
                continue

            col_id, nome, atual = resultados[0]
            novo = 0 if atual == 1 else 1
            novo_status = "✅ AUTORIZADO" if novo else "❌ BLOQUEADO"
            confirmar = input(f"  Alterar {nome} para {novo_status}? (s/n): ").strip().lower()
            if confirmar == "s":
                c.execute("UPDATE colaboradores SET autorizado = ? WHERE id = ?", (novo, col_id))
                conn.commit()
                print(f"  ✔ Acesso de {nome} atualizado para {novo_status}")

        # ── REMOVER ────────────────────────────────────────────────────────
        elif opcao == "3":
            print("\n[ REMOVER COLABORADOR ]")
            listar_colaboradores(c)
            busca = input("\n  Nome do colaborador a remover: ").strip()
            c.execute("SELECT id, nome FROM colaboradores WHERE nome LIKE ?", (f"%{busca}%",))
            resultados = c.fetchall()

            if not resultados:
                print("  ⚠️  Nenhum colaborador encontrado.")
                continue

            col_id, nome = resultados[0]
            confirmar = input(f"  Tem certeza que deseja remover '{nome}'? (s/n): ").strip().lower()
            if confirmar == "s":
                c.execute("DELETE FROM colaboradores WHERE id = ?", (col_id,))
                conn.commit()
                print(f"  ✔ {nome} removido.")

        # ── LISTAR ─────────────────────────────────────────────────────────
        elif opcao == "4":
            print("\n[ COLABORADORES CADASTRADOS ]")
            listar_colaboradores(c)

        # ── SAIR ───────────────────────────────────────────────────────────
        elif opcao == "0":
            print("\n  Saindo do cadastro.\n")
            break
        else:
            print("  Opção inválida.")

    conn.close()

if __name__ == "__main__":
    try:
        cadastrar()
    except KeyboardInterrupt:
        print("\n\n  Encerrado.\n")