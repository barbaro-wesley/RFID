#!/usr/bin/env python3
"""
interface.py — Dashboard web para visualizar registros da sala segura.
Acesse em: http://localhost:8080
"""

import sqlite3
import http.server
import json
from datetime import datetime
from urllib.parse import urlparse

DB_PATH = "sala_seguranca.db"

# ─── Queries ─────────────────────────────────────────────────────────────────

def get_dados():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # Colaboradores
    c.execute("SELECT * FROM colaboradores ORDER BY nome")
    colaboradores = [dict(r) for r in c.fetchall()]

    # Últimos 50 registros de entrada/saída
    c.execute("""
        SELECT r.id, col.nome, r.tipo, r.timestamp
        FROM registros r
        JOIN colaboradores col ON col.id = r.colaborador_id
        ORDER BY r.id DESC LIMIT 50
    """)
    registros = [dict(r) for r in c.fetchall()]

    # Tempo por colaborador (hoje)
    hoje = datetime.now().strftime("%Y-%m-%d")
    c.execute("""
        SELECT col.nome, r.tipo, r.timestamp
        FROM registros r
        JOIN colaboradores col ON col.id = r.colaborador_id
        WHERE r.timestamp LIKE ?
        ORDER BY col.id, r.id ASC
    """, (f"{hoje}%",))
    rows_hoje = c.fetchall()

    # Calcular tempo por colaborador
    tempos = {}
    pendentes = {}
    for row in rows_hoje:
        nome, tipo, ts_str = row
        ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
        if tipo == "entrada":
            pendentes[nome] = ts
        elif tipo == "saida" and nome in pendentes:
            delta = (ts - pendentes[nome]).total_seconds() / 60
            tempos[nome] = tempos.get(nome, 0) + delta
            del pendentes[nome]
    for nome, ts in pendentes.items():
        delta = (datetime.now() - ts).total_seconds() / 60
        tempos[nome] = tempos.get(nome, 0) + delta

    # Tentativas não autorizados
    c.execute("""
        SELECT col.nome, COUNT(*) as qtd
        FROM tentativas_nao_autorizadas tna
        JOIN colaboradores col ON col.id = tna.colaborador_id
        GROUP BY tna.colaborador_id ORDER BY qtd DESC
    """)
    nao_autorizados = [dict(r) for r in c.fetchall()]

    # Tentativas de invasão
    c.execute("SELECT tag_id, timestamp FROM tentativas_invasao ORDER BY id DESC LIMIT 20")
    invasoes = [dict(r) for r in c.fetchall()]
    total_invasoes = len(invasoes)

    conn.close()
    return {
        "colaboradores": colaboradores,
        "registros": registros,
        "tempos_hoje": [{"nome": k, "minutos": round(v)} for k, v in tempos.items()],
        "nao_autorizados": nao_autorizados,
        "invasoes": invasoes,
        "total_invasoes": total_invasoes,
    }


# ─── HTML ────────────────────────────────────────────────────────────────────

HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Sala Segura NDA — Dashboard</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Barlow:wght@400;600;700&display=swap');

  :root {
    --bg:       #0a0c10;
    --surface:  #111520;
    --border:   #1e2a3a;
    --green:    #00ff88;
    --red:      #ff3355;
    --yellow:   #ffd600;
    --blue:     #00b4ff;
    --text:     #c8d8e8;
    --dim:      #546070;
    --mono:     'Share Tech Mono', monospace;
    --sans:     'Barlow', sans-serif;
  }
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    min-height: 100vh;
  }
  header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 16px 32px;
    display: flex;
    align-items: center;
    gap: 16px;
  }
  header .logo {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--green);
    letter-spacing: 3px;
    text-transform: uppercase;
  }
  header h1 {
    font-size: 18px;
    font-weight: 700;
    color: #fff;
    letter-spacing: 1px;
  }
  header .tag {
    margin-left: auto;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--dim);
  }
  .grid {
    display: grid;
    grid-template-columns: 340px 1fr;
    gap: 0;
    height: calc(100vh - 60px);
  }
  .sidebar {
    background: var(--surface);
    border-right: 1px solid var(--border);
    overflow-y: auto;
    padding: 24px 20px;
    display: flex;
    flex-direction: column;
    gap: 28px;
  }
  .main {
    overflow-y: auto;
    padding: 24px 28px;
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
  }
  .card-header {
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .card-header .icon { font-size: 16px; }
  .card-header h2 {
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: var(--dim);
  }
  .card-header .count {
    margin-left: auto;
    font-family: var(--mono);
    font-size: 12px;
    color: var(--blue);
  }
  .stat-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 16px;
    border-bottom: 1px solid var(--border);
    font-size: 13px;
  }
  .stat-row:last-child { border-bottom: none; }
  .stat-row .name { color: #fff; }
  .stat-row .val {
    font-family: var(--mono);
    font-size: 12px;
  }
  .badge {
    padding: 2px 8px;
    border-radius: 20px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
  }
  .badge.green  { background: rgba(0,255,136,.12); color: var(--green); border:1px solid rgba(0,255,136,.2); }
  .badge.red    { background: rgba(255,51,85,.12);  color: var(--red);   border:1px solid rgba(255,51,85,.2); }
  .badge.blue   { background: rgba(0,180,255,.12);  color: var(--blue);  border:1px solid rgba(0,180,255,.2); }
  .badge.yellow { background: rgba(255,214,0,.12);  color: var(--yellow);border:1px solid rgba(255,214,0,.2); }

  /* Log table */
  table { width: 100%; border-collapse: collapse; }
  th {
    font-family: var(--mono);
    font-size: 10px;
    letter-spacing: 2px;
    color: var(--dim);
    text-align: left;
    padding: 10px 16px;
    border-bottom: 1px solid var(--border);
    background: rgba(255,255,255,.02);
  }
  td {
    padding: 10px 16px;
    font-size: 13px;
    border-bottom: 1px solid rgba(30,42,58,.6);
  }
  tr:last-child td { border-bottom: none; }
  td.ts {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--dim);
  }

  /* Invasão alert */
  .alert-box {
    margin: 16px;
    padding: 14px 16px;
    border-radius: 6px;
    background: rgba(255,51,85,.08);
    border: 1px solid rgba(255,51,85,.25);
    font-size: 13px;
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .alert-num {
    font-family: var(--mono);
    font-size: 36px;
    font-weight: 700;
    color: var(--red);
    line-height: 1;
  }
  .alert-label { color: var(--text); line-height: 1.4; }
  .alert-label strong { color: var(--red); display: block; font-size: 11px; text-transform: uppercase; letter-spacing: 2px; }

  /* Tempo bar */
  .bar-wrap { padding: 0 16px 14px; }
  .bar-label { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 6px; }
  .bar-label .bname { color: #fff; }
  .bar-label .bval { font-family: var(--mono); color: var(--green); }
  .bar-bg { height: 6px; background: var(--border); border-radius: 3px; overflow: hidden; }
  .bar-fill { height: 100%; background: var(--green); border-radius: 3px; transition: width .4s; }

  .refresh-btn {
    margin: 16px;
    padding: 8px 18px;
    background: transparent;
    border: 1px solid var(--border);
    color: var(--dim);
    font-family: var(--mono);
    font-size: 11px;
    letter-spacing: 2px;
    text-transform: uppercase;
    border-radius: 4px;
    cursor: pointer;
    transition: all .2s;
  }
  .refresh-btn:hover { border-color: var(--blue); color: var(--blue); }

  .online-dot {
    width: 8px; height: 8px;
    background: var(--green);
    border-radius: 50%;
    display: inline-block;
    box-shadow: 0 0 6px var(--green);
    animation: pulse 2s infinite;
  }
  @keyframes pulse {
    0%,100% { opacity:1; } 50% { opacity:.3; }
  }
  ::-webkit-scrollbar { width: 4px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }
</style>
</head>
<body>
<header>
  <span class="online-dot"></span>
  <div>
    <div class="logo">⬡ NDA PROJECT ACCESS CONTROL</div>
    <h1>Sala Segura — Dashboard</h1>
  </div>
  <span class="tag" id="ts">—</span>
</header>

<div class="grid">
  <!-- SIDEBAR -->
  <aside class="sidebar">
    <!-- Invasões -->
    <div class="card">
      <div class="card-header">
        <span class="icon">🚨</span>
        <h2>Tentativas de Invasão</h2>
      </div>
      <div id="invasao-alert"></div>
    </div>

    <!-- Não autorizados -->
    <div class="card">
      <div class="card-header">
        <span class="icon">⚠️</span>
        <h2>Não Autorizados</h2>
        <span class="count" id="cnt-nao"></span>
      </div>
      <div id="nao-autorizados"></div>
    </div>

    <!-- Colaboradores -->
    <div class="card">
      <div class="card-header">
        <span class="icon">👤</span>
        <h2>Colaboradores</h2>
        <span class="count" id="cnt-col"></span>
      </div>
      <div id="colaboradores"></div>
    </div>

    <button class="refresh-btn" onclick="carregar()">⟳ Atualizar</button>
  </aside>

  <!-- MAIN -->
  <main class="main">
    <!-- Tempo hoje -->
    <div class="card">
      <div class="card-header">
        <span class="icon">⏱</span>
        <h2>Tempo na Sala — Hoje</h2>
      </div>
      <div id="tempos" style="padding:12px 0 4px;"></div>
    </div>

    <!-- Log de acessos -->
    <div class="card">
      <div class="card-header">
        <span class="icon">📋</span>
        <h2>Log de Acessos</h2>
        <span class="count" id="cnt-reg"></span>
      </div>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Colaborador</th>
              <th>Evento</th>
              <th>Timestamp</th>
            </tr>
          </thead>
          <tbody id="log-body"></tbody>
        </table>
      </div>
    </div>

    <!-- Invasões detalhes -->
    <div class="card" id="inv-card">
      <div class="card-header">
        <span class="icon">🔍</span>
        <h2>Detalhes das Invasões</h2>
      </div>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr><th>Tag ID</th><th>Timestamp</th></tr>
          </thead>
          <tbody id="inv-body"></tbody>
        </table>
      </div>
    </div>
  </main>
</div>

<script>
async function carregar() {
  document.getElementById('ts').textContent = new Date().toLocaleString('pt-BR');
  const r = await fetch('/api/dados');
  const d = await r.json();

  // Invasões
  document.getElementById('invasao-alert').innerHTML = `
    <div class="alert-box">
      <div class="alert-num">${d.total_invasoes}</div>
      <div class="alert-label">
        <strong>Tentativas detectadas</strong>
        Tags desconhecidas na entrada da sala
      </div>
    </div>`;

  // Não autorizados
  document.getElementById('cnt-nao').textContent = d.nao_autorizados.length;
  document.getElementById('nao-autorizados').innerHTML = d.nao_autorizados.length
    ? d.nao_autorizados.map(x => `
        <div class="stat-row">
          <span class="name">${x.nome}</span>
          <span class="val red" style="color:var(--red)">${x.qtd}×</span>
        </div>`).join('')
    : '<div class="stat-row" style="color:var(--dim)">Nenhuma tentativa</div>';

  // Colaboradores
  document.getElementById('cnt-col').textContent = d.colaboradores.length;
  document.getElementById('colaboradores').innerHTML = d.colaboradores.map(c => `
    <div class="stat-row">
      <span class="name">${c.nome}</span>
      <span class="badge ${c.autorizado ? 'green' : 'red'}">${c.autorizado ? 'autorizado' : 'bloqueado'}</span>
    </div>`).join('');

  // Tempos
  const maxMin = Math.max(1, ...d.tempos_hoje.map(t => t.minutos));
  document.getElementById('tempos').innerHTML = d.tempos_hoje.length
    ? d.tempos_hoje.map(t => {
        const h = Math.floor(t.minutos / 60);
        const m = t.minutos % 60;
        const pct = Math.round((t.minutos / maxMin) * 100);
        return `<div class="bar-wrap">
          <div class="bar-label">
            <span class="bname">${t.nome}</span>
            <span class="bval">${h}h ${String(m).padStart(2,'0')}min</span>
          </div>
          <div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div>
        </div>`;
      }).join('')
    : '<div style="padding:16px;color:var(--dim);font-size:13px">Nenhum registro hoje.</div>';

  // Log
  document.getElementById('cnt-reg').textContent = d.registros.length;
  document.getElementById('log-body').innerHTML = d.registros.map(r => `
    <tr>
      <td class="ts">${r.id}</td>
      <td>${r.nome}</td>
      <td><span class="badge ${r.tipo === 'entrada' ? 'green' : 'blue'}">${r.tipo}</span></td>
      <td class="ts">${r.timestamp}</td>
    </tr>`).join('');

  // Invasões detalhe
  document.getElementById('inv-body').innerHTML = d.invasoes.length
    ? d.invasoes.map(i => `
        <tr>
          <td class="ts">${i.tag_id}</td>
          <td class="ts">${i.timestamp}</td>
        </tr>`).join('')
    : '<tr><td colspan="2" style="color:var(--dim);padding:16px">Nenhuma invasão registrada.</td></tr>';
}

carregar();
setInterval(carregar, 15000); // auto-refresh a cada 15s
</script>
</body>
</html>"""


# ─── HTTP Handler ─────────────────────────────────────────────────────────────

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # silencia logs do servidor

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/" or path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode())
        elif path == "/api/dados":
            try:
                dados = get_dados()
                body = json.dumps(dados, ensure_ascii=False).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode())
        else:
            self.send_response(404)
            self.end_headers()


def main():
    PORT = 8080
    server = http.server.HTTPServer(("", PORT), Handler)
    print(f"Dashboard rodando em http://localhost:{PORT}")
    print("Ctrl+C para encerrar.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")


if __name__ == "__main__":
    main()
