# Sistema de Acesso — Sala Segura 
# Nomes e RA
Wesley Barbaro -1134832
Lucas Ferrari - 1134435
Wendel Barbaro - 1134430


### 2. Rodar o sistema principal
```bash
python3 sistema_rfid.py
```

Para encerrar: **Ctrl+C** → exibe o relatório final.

### 3. (Opcional) Abrir o dashboard
Em outro terminal:
```bash
python3 interface.py
```
Acesse no navegador: **http://localhost:8080**
(ou `http://<IP-da-Raspberry>:8080` da sua rede)

---

## Tags de teste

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


## Relatório final (Ctrl+C)

Exibe:
- Tempo total de cada colaborador autorizado na sala
- Tentativas de colaboradores não autorizados (nome + quantidade)
- Total de tentativas de invasão (tag desconhecida)
