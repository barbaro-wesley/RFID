# Sistema de Acesso — Sala Segura NDA
## Estúdio de Games | Raspberry Pi + RFID

---

## Arquivos

| Arquivo             | Função                                      |
|---------------------|---------------------------------------------|
| `sistema_rfid.py`   | Lógica principal (RFID + GPIO + SQLite)     |
| `popular_banco.py`  | Popula o banco com colaboradores de teste   |
| `interface.py`      | Dashboard web para visualizar os registros  |
| `sala_seguranca.db` | Banco SQLite (criado automaticamente)       |

---

## Instalação na Raspberry Pi

```bash
# Dependências do leitor RFID
pip install mfrc522 RPi.GPIO
```

> No PC/simulação, nenhuma dependência extra é necessária (só Python 3).

---

## Como usar

### 1. Popular o banco (primeira vez)
```bash
python3 popular_banco.py
```

### 2. Rodar o sistema principal
```bash
python3 sistema_rfid.py
```
- **Na Raspberry:** lê automaticamente as tags RFID.
- **No PC (simulação):** pede o ID da tag pelo terminal.

Para encerrar: **Ctrl+C** → exibe o relatório final.

### 3. (Opcional) Abrir o dashboard
Em outro terminal:
```bash
python3 interface.py
```
Acesse no navegador: **http://localhost:8080**
(ou `http://<IP-da-Raspberry>:8080` da sua rede)

---

## Tags de teste (popular_banco.py)

| Tag ID      | Nome            | Acesso       |
|-------------|-----------------|--------------|
| 123456789   | Ana Lima        | ✅ Autorizado |
| 987654321   | Carlos Souza    | ✅ Autorizado |
| 111222333   | Beatriz Costa   | ✅ Autorizado |
| 444555666   | Diego Martins   | ❌ Bloqueado  |
| 777888999   | Fernanda Neto   | ❌ Bloqueado  |
| (qualquer outro) | —          | 🚨 Invasão   |

---

## Lógica de Entrada/Saída

O sistema usa o **último evento do colaborador no dia** para decidir:

- Último evento = **nenhum** ou **saída** → registra **entrada**
  - Primeira vez no dia → "Bem-vindo, {nome}"
  - Já entrou antes → "Bem-vindo de volta, {nome}"
  - → LED Verde 5s
- Último evento = **entrada** → registra **saída**
  - → "Até logo, {nome}" + LED Verde 5s

---

## Pinos GPIO (Raspberry Pi — modo BOARD)

| LED         | Pino físico | BCM |
|-------------|-------------|-----|
| Verde       | 11          | 17  |
| Vermelho    | 13          | 27  |

---

## Relatório final (Ctrl+C)

Exibe:
- Tempo total de cada colaborador autorizado na sala
- Tentativas de colaboradores não autorizados (nome + quantidade)
- Total de tentativas de invasão (tag desconhecida)
