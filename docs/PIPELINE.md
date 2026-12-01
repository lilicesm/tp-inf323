# Pipeline de CI/CD (F5)

Arquivo: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml), executado pelo **GitHub Actions**
a cada push na `main` (e em pull requests, sem abrir issues nem fazer deploy).

```
push na main
   ├── testes ──────────► deploy (só se "testes" passou) ──► Render (produção)
   │    ruff + pytest           dispara o deploy hook e espera
   │                            /api/saude mostrar o commit novo
   └── smells (em paralelo)
        detecta God Class ──► abre 1 issue por ocorrência (rótulo god-class)
```

## Jobs

| Job | O que faz | Ferramentas |
|---|---|---|
| `testes` | `ruff check .` (regras anti smell da F4) e `pytest` com cobertura | Python 3.12, ruff, pytest, pytest-cov |
| `smells` | `ferramentas/detectar_god_class.py` mede cada classe de `src/`; `ferramentas/registrar_issues.py` abre as issues | `ast` do Python, GitHub CLI (`gh`) |
| `deploy` | `needs: testes`: se algum teste falhar, o job nem roda. Chama o deploy hook do Render e espera a versão nova no ar | curl, jq, Render |

## Smell detectado: God Class

Uma classe é considerada God Class quando passa de **pelo menos um** limite:

| Métrica | Limite | Por quê |
|---|---|---|
| Métodos | 10 | classe com responsabilidades demais |
| Linhas | 100 | classe grande demais para entender de uma vez |
| Atributos de instância (`self.x = ...`) | 7 | classe que concentra estado demais |

Os limites ficam no topo de `detectar_god_class.py` (`MAX_METODOS`, `MAX_LINHAS`, `MAX_ATRIBUTOS`).
A maior classe atual do sistema (`ServicoEscala`) tem 8 métodos.

## Regras das issues

- Título: `God Class: <Classe> (<arquivo>)`, com rótulo `god-class`.
- Não duplica: se já existe issue **aberta** com o mesmo título, não abre outra.
- Fechamento: um commit com `Closes #N` (ou `Fixes`, `Resolves`) fecha a issue N ao chegar na `main`.
- Se o commit fecha a issue mas o smell continua, o pipeline trata a issue N como fechada
  e **abre uma nova na mesma execução**.

## Configuração (uma vez)

1. **Render** (https://render.com, conta gratuita): *New → Web Service* → repositório `tp-inf323`.
   - Branch: `main` · Language: Python 3 · Instance: Free
   - Build Command: `pip install ".[prod]"`
   - Start Command: `gunicorn "escala.web:create_app()" --bind 0.0.0.0:$PORT`
   - Advanced → Health Check Path: `/api/saude` · Auto-Deploy: **Off**
     (quem faz o deploy é o pipeline, e só depois dos testes)
   - Environment: `PYTHON_VERSION` = `3.12.7`
   - Os mesmos valores estão em [`render.yaml`](../render.yaml) (infraestrutura como código).
2. No Render, em *Settings → Deploy Hook*, copie a URL do hook.
3. No GitHub, em *Settings → Secrets and variables → Actions*:
   - aba **Secrets**: `RENDER_DEPLOY_HOOK` = URL do hook
   - aba **Variables**: `URL_PRODUCAO` = endereço do site (ex.: `https://tp-inf323.onrender.com`, sem `/` no final)
4. Em *Actions → CI/CD → Run workflow*, rode uma vez para conferir que os três jobs ficam verdes.

Observação: o plano gratuito do Render "dorme" após ~15 min sem acesso; o primeiro acesso leva ~1 min.
Os dados ficam em memória e são zerados a cada deploy.

## Rodar localmente

```bash
python ferramentas/detectar_god_class.py src
pytest tests/test_detectar_god_class.py tests/test_registrar_issues.py
```
