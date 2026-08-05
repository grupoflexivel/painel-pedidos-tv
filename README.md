<div align="center">

<img src="logo.png" alt="Grupo Flexível" width="220"/>

# 📺 Painel de Pedidos — TV Corporativa

**Automação (RPA) que autentica no ERP CSW/Consistem, abre a rotina de pedidos e mantém o painel em tela cheia numa TV corporativa — atualizando sozinho, se recuperando de quedas e encerrando no horário programado, sem intervenção humana.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-RPA-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)
![Chrome](https://img.shields.io/badge/Chrome-Kiosk%20Mode-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white)

![Status](https://img.shields.io/badge/status-em%20produção-success?style=flat-square)
![Platform](https://img.shields.io/badge/plataforma-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/licença-Proprietária-lightgrey?style=flat-square)

</div>

---

## 📌 Descrição do Projeto

Havia sempre a necessidade de acompanhar com frequência a tela de pedidos liberados com a finalidade de identificar um novo pedido disponível para faturamento.

Esta automação **elimina esse trabalho manual e roda de forma totalmente autônoma**. Utilizando **Playwright**, ela abre o **Google Chrome em modo kiosk (tela cheia total)**, autentica no ERP **CSW/Consistem**, executa a rotina de pedidos (**GCFEPVC600**), aplica os filtros e deixa o resultado em exibição contínua na TV.

> 📊 **O painel fica sempre atualizado — e se algo cair, ele se recupera sozinho.**

A aplicação foi desenhada para o cenário de "liga e esquece": ela **se atualiza periodicamente**, **renova a sessão de tempos em tempos**, **se recupera automaticamente** de quedas de internet/ERP, **fecha sozinha** as abas de notícia que o ERP abre e **encerra no horário programado**, desconectando a sessão no ERP ao final do expediente.

---

## ✨ Funcionalidades

- ✅ **Login automatizado no ERP** — acesso ao CSW/Consistem via Playwright, com limpeza do campo de usuário/senha (evita concatenar credenciais salvas).
- ✅ **Abertura automática da rotina** — executa a rotina `GCFEPVC600`, preenche o período (dos últimos 30 dias até 7 dias à frente) e aplica os filtros.
- ✅ **Filtro "Faturado" desmarcado automaticamente** — garante a visão correta de pedidos no painel.
- ✅ **Tela cheia real (modo TV)** — Chrome em modo kiosk + reforço de fullscreen via Chrome DevTools Protocol (CDP), sem barra de tarefas nem barra de endereço.
- ✅ **Atualização periódica** — reclica em "Consultar" a cada 5 minutos (configurável) mantendo os dados frescos.
- ✅ **Auto-recuperação de quedas** — reinicia o fluxo automaticamente quando o ERP/internet cai, sem precisar ir até o local.
- ✅ **Renovação de sessão** — encerra e reinicia a sessão a cada 30 minutos (configurável) para evitar sessões travadas.
- ✅ **Detecção de falhas** — reinicia antecipadamente após N cliques de "Consultar" falharem em sequência.
- ✅ **Fechamento de abas fantasma** — fecha automaticamente as notícias que o ERP abre em novas abas e devolve o foco ao painel, sem deixar a TV presa numa aba estranha.
- ✅ **Encerramento programado** — no horário definido, desconecta do ERP e fecha o navegador.
- ✅ **Registro completo de logs** — cada etapa é registrada em arquivo para auditoria e diagnóstico.

---

## 🛠️ Tecnologias Utilizadas

| Categoria | Tecnologia |
|-----------|------------|
| **Linguagem** | Python 3.10+ |
| **Automação de navegador (RPA)** | Playwright |
| **Navegador** | Google Chrome (modo kiosk) |
| **Controle de janela / tela cheia** | Chrome DevTools Protocol (CDP) |
| **Variáveis de ambiente** | python-dotenv |

---

## 📋 Pré-requisitos

Para executar a aplicação são necessários os seguintes requisitos:

- 🐍 **Python 3.10** (ou superior) instalado — [python.org/downloads](https://www.python.org/downloads/)
- 📦 **pip** disponível no `PATH` (já incluso no instalador oficial do Python)
- 🪟 **Windows** — a automação, o modo kiosk e a inicialização são pensados para o ambiente Windows
- 🌐 **Google Chrome** instalado (a automação usa o canal `chrome`)
- 🎭 **Navegadores do Playwright** instalados (`playwright install`)
- 🔐 **Acesso ao ERP CSW/Consistem** — URL, usuário e senha válidos
- 📺 **TV / monitor** para exibição do painel

---

## ⚙️ Configuração (variáveis de ambiente)

As credenciais e parâmetros **não ficam no código** — são lidos de um arquivo `.env` na raiz do projeto. Crie o arquivo com o seguinte conteúdo:

```env
# --- Acesso ao ERP (obrigatório) ---
CSW_URL=http://SEU_ERP/
CSW_USER=seu_usuario
CSW_PASS=sua_senha

# --- Parâmetros do painel (opcionais — têm padrão no código) ---
CSW_ROTINA=GCFEPVC600
INTERVALO_ATUALIZACAO_S=300
HORARIO_ENCERRAMENTO=18:30
INTERVALO_SESSAO_MIN=30
RECONEXAO_DELAY_S=60
MAX_FALHAS_CONSECUTIVAS=3
```

| Variável | Obrigatória | Padrão | Descrição |
|----------|:-----------:|:------:|-----------|
| `CSW_URL` | ✅ | — | Endereço do ERP CSW/Consistem |
| `CSW_USER` | ✅ | — | Usuário de acesso ao ERP |
| `CSW_PASS` | ✅ | — | Senha de acesso ao ERP |
| `CSW_ROTINA` | ❌ | `GCFEPVC600` | Código da rotina do ERP a ser aberta |
| `INTERVALO_ATUALIZACAO_S` | ❌ | `300` | Intervalo (segundos) entre cada clique em "Consultar" |
| `HORARIO_ENCERRAMENTO` | ❌ | *(vazio)* | Horário `HH:MM` de encerramento automático. Vazio = nunca encerra |
| `INTERVALO_SESSAO_MIN` | ❌ | `30` | A cada quantos minutos a sessão é renovada (auto-recuperação) |
| `RECONEXAO_DELAY_S` | ❌ | `60` | Espera (segundos) antes de retentar quando um ciclo falha |
| `MAX_FALHAS_CONSECUTIVAS` | ❌ | `3` | Falhas de "Consultar" seguidas antes de reiniciar a sessão |

> ⚠️ **Nunca versione o arquivo `.env`** — ele já está no `.gitignore` para proteger as credenciais.

---

## 🚀 Como Executar o Projeto

### 1️⃣ Clonar o repositório

```bash
git clone https://github.com/grupoflexivel/painel-pedidos-tv.git
cd painel-pedidos-tv
```

### 2️⃣ Criar e ativar um ambiente virtual

```bash
# Criação
python -m venv venv

# Ativação (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Ativação (Windows CMD)
venv\Scripts\activate.bat
```

### 3️⃣ Instalar as dependências

```bash
pip install -r requirements.txt
```

Em seguida, instale os navegadores utilizados pelo Playwright:

```bash
playwright install
```

### 4️⃣ Configurar as variáveis de ambiente

Crie o arquivo `.env` conforme a seção [⚙️ Configuração](#️-configuração-variáveis-de-ambiente).

### 5️⃣ Executar a aplicação

```bash
python main.py
```

Ao rodar, a automação executa todo o fluxo de forma autônoma:

1. **Abre o Chrome** em modo kiosk (tela cheia total).
2. **Realiza o login** no ERP CSW/Consistem.
3. **Executa a rotina** `GCFEPVC600`, preenche o período e desmarca o filtro "Faturado".
4. **Clica em "Consultar"** e entra no **modo TV**.
5. **Mantém o painel atualizado**, se recuperando de quedas até o horário de encerramento.

> 💡 **Para sair do modo kiosk**, use `Alt + F4` (não há barra nem botão de fechar em tela cheia).

---

### 🖥️ (Opcional) Inicialização automática na TV

Para que o painel suba sozinho quando a máquina da TV ligar, utilize o script [`acessa_pedidos.bat`](acessa_pedidos.bat) na **Inicialização do Windows** ou no **Agendador de Tarefas**:

```bat
@echo off
title Inicializador do Consistem

cd /d "C:\Automacoes\AbrePedidosLiberados"

:: Tempo de espera em segundos
set ESPERA=20

:: Caminho do Python (venv)
set PYTHON_PATH="C:\Automacoes\AbrePedidosLiberados\venv\Scripts\python.exe"

:: Caminho do script
set SCRIPT_PATH="C:\Automacoes\AbrePedidosLiberados\main.py"

echo Aguardando %ESPERA% segundos para o sistema estabilizar...
timeout /t %ESPERA% /nobreak

%PYTHON_PATH% %SCRIPT_PATH%

exit
```

O `timeout` inicial dá tempo para a rede/estação estabilizar antes de abrir o navegador.

---

## 🔄 Modo TV & Auto-recuperação

Esta é a espinha dorsal do projeto: rodar **sem supervisão** o dia inteiro.

| Comportamento | Como funciona |
|---------------|---------------|
| 🔁 **Atualização** | Reclica em "Consultar" a cada `INTERVALO_ATUALIZACAO_S` (padrão 5 min). |
| ♻️ **Renovação de sessão** | A cada `INTERVALO_SESSAO_MIN` (padrão 30 min) faz logout, fecha e refaz o login — evita sessões velhas travadas. |
| 🌐 **Queda de ERP/internet** | Se o ciclo falha ao iniciar, aguarda `RECONEXAO_DELAY_S` (padrão 60 s) e tenta de novo, em loop, até normalizar. |
| ⚠️ **Falha durante exibição** | Após `MAX_FALHAS_CONSECUTIVAS` cliques de "Consultar" falharem seguidos (padrão 3), reinicia a sessão antecipadamente. |
| 🗂️ **Abas fantasma** | Um monitor fecha automaticamente qualquer aba nova que o ERP abrir (ex.: notícias) e devolve o foco ao painel. |
| ⏰ **Encerramento** | Ao atingir `HORARIO_ENCERRAMENTO`, desconecta a sessão no ERP e fecha o navegador. |

### 🗂️ Como o monitor de abas funciona

O CSW abre notícias em abas novas, que **roubam o foco e cobrem o painel** na TV. A defesa tem duas camadas, ambas em [`abre_tela_pedidos.py`](abre_tela_pedidos.py):

| Camada | Função | Quando age |
|--------|--------|------------|
| **Reativa** | `monitorar_abas(context, page)` | Registra um handler no evento `page` do contexto — a aba é fechada no instante em que aparece. Registrado em `main.py` **antes do login**, porque o ERP já abre notícia na primeira tela. |
| **Varredura** | `fechar_abas_fantasma(context, page)` | Percorre as abas abertas e fecha o que não for o painel. Roda a cada 1 s durante o modo TV. |

> ⚠️ **Por que as duas?** O Playwright síncrono só despacha eventos durante uma chamada a ele. Enquanto a automação dorme em `time.sleep`, o handler não roda — uma aba nova ficaria de pé até o `Consultar` seguinte (até 5 min depois). Por isso o modo TV espera com `pausa_monitorando()`, que varre as abas e usa `page.wait_for_timeout()` no lugar do `time.sleep`.

Fechar uma aba nunca derruba o ciclo: falhas ficam em `DEBUG` no log, já que aba fantasma teimosa é incômodo visual, não motivo para reiniciar a sessão. Cada fechamento é registrado como `Aba nova detectada:` ou `Fechando aba fantasma:`.

---

## 📂 Estrutura de Pastas

```
.
├── main.py                  # Ponto de entrada: orquestra os ciclos, kiosk/fullscreen e auto-recuperação
├── abre_tela_pedidos.py     # Login, abertura da rotina, modo TV, monitor de abas e logout
├── acessa_pedidos.bat       # Script de inicialização (Windows)
├── requirements.txt         # Dependências do projeto
├── .env                     # Variáveis de ambiente (NÃO versionado)
├── chrome_profile_tv/       # Perfil dedicado do Chrome (criado automaticamente)
├── logs/                    # Registros de execução (rpa_pedidos.log)
├── logo.png                 # Identidade visual
└── README.md
```

---

## 📄 Fluxo de Execução

```mermaid
flowchart TD
    A[main.py] --> B[Abre Chrome em modo kiosk / tela cheia]
    B --> D[Ativa o monitor de abas fantasma]
    D --> C[Login no ERP CSW/Consistem]
    C --> E[Executa rotina GCFEPVC600]
    E --> F[Preenche período + desmarca 'Faturado']
    F --> G[Clica em Consultar]
    G --> H{Modo TV}
    H -->|a cada 5 min| G
    H -->|a cada 30 min / falhas| C
    H -->|horário de encerramento| I[Logout no ERP + fecha navegador]
```

---

## 👥 Autores / Contribuidores

| Autor | Contato |
|-------|---------|
| **Equipe de TI — Grupo Flexível** | 📧 [sistemas@grupoflexivel.com.br](mailto:sistemas@grupoflexivel.com.br) |

---

## 📄 Licença

Projeto **proprietário** — desenvolvido para uso interno do **Grupo Flexível**. Todos os direitos reservados.

<div align="center">

Feito com 🐍 e ☕ pelo time de **TI do Grupo Flexível**

</div>
