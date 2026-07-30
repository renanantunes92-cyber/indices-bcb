# Índices Econômicos BR

Dashboard local (Streamlit) que busca automaticamente os índices IPCA,
IPCA-15, IGP-M, IPC-Fipe e IPA-DI na API pública do Banco Central (SGS) e
exibe:

- O percentual **acumulado em 12 meses** de cada índice (cards no topo)
- Os **valores mensais** de cada índice (gráfico small-multiples + tabela)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

## Rodar o dashboard

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

Abre em `http://localhost:8501`. O botão **Atualizar agora** busca dados
novos na hora; sem isso, o app lê o cache local em `data/cache.json`.

## Atualizar os dados manualmente

```powershell
.\.venv\Scripts\python.exe update_data.py
```

Grava o resultado em `data/cache.json` e o log em `logs/update.log`.

## Agendar atualização automática diária (Windows Task Scheduler)

```powershell
.\scripts\register_task.ps1
```

Registra a tarefa `IndicesBCB_UpdateData`, que roda `update_data.py` todo
dia às 06:00, mesmo com o dashboard fechado. Para testar imediatamente:

```powershell
Start-ScheduledTask -TaskName "IndicesBCB_UpdateData"
```

Para remover a tarefa:

```powershell
.\scripts\unregister_task.ps1
```

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

## Estrutura

```
app.py                  # Dashboard Streamlit
update_data.py          # Script standalone chamado pelo Task Scheduler
src/bcb_indices/
  config.py              # Índices monitorados e parâmetros
  models.py              # Dataclasses
  bcb_client.py          # Cliente HTTP da API SGS/BCB
  calculations.py        # Cálculo do acumulado 12 meses
  cache_store.py         # Cache local em JSON (leitura/escrita atômica)
  data_service.py        # Orquestração: fetch + cálculo + merge + fallback
scripts/
  register_task.ps1       # Registra a tarefa agendada
  unregister_task.ps1     # Remove a tarefa agendada
tests/                   # Testes automatizados (pytest)
data/cache.json          # Gerado em runtime (gitignored)
logs/update.log          # Gerado em runtime (gitignored)
```
