
import sqlite3
from sistema_rfid import inicializar_banco, DB_PATH

COLABORADORES = [
    ("123456789",  "Ana Lima",      1),
    ("987654321",  "Carlos Souza",  1),
    ("111222333",  "Beatriz Costa", 1),
    ("444555666",  "Diego Martins", 0),  
    ("777888999",  "Fernanda Neto", 0),  # cadastrado mas sem acesso
]

def popular():
    inicializar_banco()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for tag_id, nome, autorizado in COLABORADORES:
        c.execute("""
            INSERT OR IGNORE INTO colaboradores (tag_id, nome, autorizado)
            VALUES (?, ?, ?)
        """, (tag_id, nome, autorizado))
    conn.commit()
    conn.close()
    print("✅ Banco populado com sucesso!")
    print("\nTags cadastradas:")
    print("  AUTORIZADOS:")
    for tag_id, nome, aut in COLABORADORES:
        status = "✅ AUTORIZADO" if aut else "❌ SEM ACESSO"
        print(f"    [{tag_id}] {nome} — {status}")

if __name__ == "__main__":
    popular()
