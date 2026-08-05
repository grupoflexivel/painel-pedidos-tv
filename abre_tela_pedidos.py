import logging
import os
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright
from pathlib import Path
from dotenv import load_dotenv
import time

load_dotenv()

logger = logging.getLogger(__name__)

def get_env(name: str, required: bool = False) -> str:
    value = os.getenv(name)
    if required and not value:
        raise ValueError(f"Variavel obrigatoria ausente: {name}")
    return value


CSW_URL = get_env("CSW_URL", required=True)
CSW_USER = get_env("CSW_USER", required=True)
CSW_PASS = get_env("CSW_PASS", required=True)

# Codigo da rotina do CSW a ser aberta.
CSW_ROTINA = get_env("CSW_ROTINA") or "GCFEPVC600"

# Intervalo (em segundos) entre cada novo clique em "Consultar" na TV.
INTERVALO_ATUALIZACAO_S = int(get_env("INTERVALO_ATUALIZACAO_S") or "300")

# Horario (HH:MM) em que a aplicacao encerra sozinha. Vazio = nunca encerra.
HORARIO_ENCERRAMENTO = get_env("HORARIO_ENCERRAMENTO") or ""

# A cada quantos minutos a sessao e encerrada e o fluxo reinicia (auto-recuperacao).
INTERVALO_SESSAO_MIN = int(get_env("INTERVALO_SESSAO_MIN") or "30")

# Espera (segundos) antes de retentar quando um ciclo falha (ERP/internet fora).
RECONEXAO_DELAY_S = int(get_env("RECONEXAO_DELAY_S") or "60")

# Quantos cliques de 'Consultar' podem falhar seguidos antes de reiniciar a sessao.
MAX_FALHAS_CONSECUTIVAS = int(get_env("MAX_FALHAS_CONSECUTIVAS") or "3")

SELECTOR_USER = 'input[placeholder="Usuário"]'
SELECTOR_PASS = 'input[placeholder="Senha"]'
SELECTOR_BUTTON = 'button.loginButton:has-text("Acessar")'

def preencher_datas():
    hoje = datetime.now().date()

    data_passada = hoje - timedelta(days=30)
    data_futura = hoje + timedelta(days=7)

    # 3. Formatar as datas como DDMMYYYY (ex: "09062026" e "25062026")
    str_data_passada = data_passada.strftime("%d%m%Y")
    str_data_futura = data_futura.strftime("%d%m%Y")
    

    return str_data_passada, str_data_futura, hoje

def tempo_espera(s: int):
    time.sleep(s)

def pressiona_tecla_e_espera(page,tecla: str, espera: float = 1):
    page.keyboard.press(tecla)
    tempo_espera(espera)

def ativar_fullscreen(page) -> None:
    """Coloca a janela do Chrome em tela cheia (equivalente ao F11) via CDP.

    O F11 e um atalho do proprio Chrome e nao pode ser enviado pelo teclado do
    Playwright. E os flags de launch (--kiosk / --start-fullscreen) costumam ser
    ignorados quando o Playwright abre o navegador. A forma confiavel e usar o
    Chrome DevTools Protocol: Browser.setWindowBounds com windowState
    'fullscreen'. E puro Playwright (CDP), sem pyautogui, e o estado da janela
    sobrevive as navegacoes da pagina.
    """
    logger.debug("Ativando tela cheia via CDP (Browser.setWindowBounds)...")

    try:
        cdp = page.context.new_cdp_session(page)
        info = cdp.send("Browser.getWindowForTarget")
        window_id = info["windowId"]

        # Algumas transicoes de estado exigem passar por 'normal' antes.
        cdp.send("Browser.setWindowBounds", {
            "windowId": window_id,
            "bounds": {"windowState": "normal"},
        })
        cdp.send("Browser.setWindowBounds", {
            "windowId": window_id,
            "bounds": {"windowState": "fullscreen"},
        })

        tempo_espera(1)

        logger.info("Tela cheia ativada (CDP).")

    except Exception as exc:
        logger.warning("Nao foi possivel ativar tela cheia via CDP: %s", exc)

def fechar_aba(aba, page_principal) -> None:
    """Fecha `aba` e devolve o foco ao painel, sem deixar erro escapar.

    Nunca deve derrubar o ciclo: uma aba fantasma que resistiu a fechar e
    um incomodo visual, nao um motivo para reiniciar a sessao.
    """
    try:
        aba.close()
    except Exception as exc:
        logger.debug("Falha ao fechar aba fantasma: %s", exc)

    try:
        page_principal.bring_to_front()
    except Exception as exc:
        logger.debug("Falha ao devolver o foco ao painel: %s", exc)

def fechar_abas_fantasma(context, page_principal) -> int:
    """Fecha as abas extras abertas no contexto. Retorna quantas fechou.

    Rede de seguranca do handler registrado em `monitorar_abas`: enquanto a
    automacao dorme em time.sleep o Playwright nao despacha eventos, entao
    uma aba pode surgir e so ser percebida na varredura seguinte.
    """
    fechadas = 0

    for aba in list(context.pages):
        if aba == page_principal or aba.is_closed():
            continue

        logger.info("Fechando aba fantasma: %s", aba.url or "(sem url)")
        fechar_aba(aba, page_principal)
        fechadas += 1

    return fechadas

def monitorar_abas(context, page_principal) -> None:
    """Passa a fechar sozinho qualquer aba nova que o ERP abrir.

    O CSW abre noticias em abas novas, que roubam o foco e cobrem o painel
    na TV. O handler abaixo reage no instante em que a aba aparece; a
    varredura de `fechar_abas_fantasma` cobre o resto.
    """
    def ao_abrir_aba(nova_aba) -> None:
        if nova_aba == page_principal:
            return

        logger.info("Aba nova detectada: %s. Fechando...", nova_aba.url or "(sem url)")
        fechar_aba(nova_aba, page_principal)

    context.on("page", ao_abrir_aba)
    logger.debug("Monitor de abas ativo.")

def esta_marcado(container) -> bool:
    """Diz se o checkbox 'Faturado' esta marcado.

    Markup do CSW (Semantic UI), com as duas classes no mesmo elemento:
        <div class="ui checkbox cswcheckboxItem">
            <input class="hidden" readonly type="checkbox" value="1">
            <label>Faturado</label>
        </div>

    Marcado = input.checked true e/ou classe 'checked' no container. Os dois
    sao consultados porque, durante a renderizacao, um chega antes do outro.
    """
    if container.locator('input[type="checkbox"]').first.is_checked():
        return True

    classe = container.get_attribute("class") or ""
    return "checked" in classe

def desmarcar_faturado(page) -> None:
    logger.debug("Desmarcando o filtro 'Faturado'...")

    try:
        checkbox = page.locator(
            'div.cswcheckboxItem:has(label:text-is("Faturado"))'
        ).first
        checkbox.wait_for(state="visible", timeout=30000)

        # So clica se estiver marcado, para nao remarcar sem querer.
        if not esta_marcado(checkbox):
            logger.info("Filtro 'Faturado' ja estava desmarcado.")
            return

        # O <input> do Semantic UI fica escondido (class="hidden"): o clique
        # precisa ser no label, nunca no input em si.
        checkbox.locator('label').first.click(timeout=10000)
        tempo_espera(1)

        if esta_marcado(checkbox):
            logger.warning("Filtro 'Faturado' continua marcado apos o clique.")
        else:
            logger.info("Filtro 'Faturado' desmarcado com sucesso.")

    except Exception as exc:
        logger.warning("Nao foi possivel desmarcar 'Faturado': %s", exc)

def clicar_consultar(page) -> bool:
    """Clica em 'Consultar'. Retorna True em sucesso, False em falha."""
    logger.debug("Clicando no botao 'Consultar'...")

    try:
        botao = page.locator('button[data-widget-id="btConsultar"]').first
        botao.wait_for(state="visible", timeout=30000)
        botao.click(timeout=10000)
        logger.info("Botao 'Consultar' clicado com sucesso.")
        return True

    except Exception as exc:
        logger.warning("Nao foi possivel clicar em 'Consultar': %s", exc)
        return False

def hora_de_encerrar() -> bool:
    """Retorna True se ja passou do HORARIO_ENCERRAMENTO (HH:MM) definido."""
    if not HORARIO_ENCERRAMENTO:
        return False

    try:
        limite = datetime.strptime(HORARIO_ENCERRAMENTO, "%H:%M").time()
    except ValueError:
        logger.warning(
            "HORARIO_ENCERRAMENTO invalido: %r (use HH:MM). Ignorando.",
            HORARIO_ENCERRAMENTO,
        )
        return False

    return datetime.now().time() >= limite

def pausa_monitorando(page) -> None:
    """Espera 1s vigiando abas fantasma.

    Usa page.wait_for_timeout no lugar de time.sleep porque so durante uma
    chamada ao Playwright os eventos do contexto (entre eles o 'page' que
    dispara o monitor) sao despachados - dormindo em time.sleep uma aba
    nova ficaria de pe ate o proximo 'Consultar', varios minutos depois.
    """
    try:
        fechar_abas_fantasma(page.context, page)
        page.wait_for_timeout(1000)

    except Exception as exc:
        # Painel indisponivel: quem trata isso e o clicar_consultar, com a
        # contagem de falhas consecutivas. Aqui so nao deixamos parar o loop.
        logger.debug("Falha ao vigiar abas: %s", exc)
        tempo_espera(1)

def mantem_e_atualiza(page, duracao_max_s: int | None = None) -> bool:
    """Reclica em 'Consultar' periodicamente ate o ciclo terminar.

    Retorna:
        True  -> atingiu o HORARIO_ENCERRAMENTO (encerrar em definitivo).
        False -> expirou a duracao_max_s do ciclo (reiniciar a sessao).
    """
    logger.info(
        "Modo TV ativo. Reclicando em 'Consultar' a cada %ss...",
        INTERVALO_ATUALIZACAO_S,
    )

    if HORARIO_ENCERRAMENTO:
        logger.info("Encerramento automatico programado para %s.", HORARIO_ENCERRAMENTO)

    inicio = time.monotonic()
    falhas_seguidas = 0

    while True:
        # Espera em blocos de 1s para reagir rapido aos horarios/limites
        # e para fechar abas fantasma assim que aparecerem.
        for _ in range(INTERVALO_ATUALIZACAO_S):
            if hora_de_encerrar():
                logger.info(
                    "Horario de encerramento (%s) atingido. Saindo do modo TV.",
                    HORARIO_ENCERRAMENTO,
                )
                return True

            if duracao_max_s is not None and (time.monotonic() - inicio) >= duracao_max_s:
                logger.info(
                    "Tempo de sessao (%ss) atingido. Encerrando ciclo para reiniciar.",
                    duracao_max_s,
                )
                return False

            pausa_monitorando(page)

        if clicar_consultar(page):
            falhas_seguidas = 0
        else:
            falhas_seguidas += 1
            logger.warning(
                "Consultar falhou %d vez(es) seguida(s) (limite: %d).",
                falhas_seguidas,
                MAX_FALHAS_CONSECUTIVAS,
            )

            if falhas_seguidas >= MAX_FALHAS_CONSECUTIVAS:
                logger.warning(
                    "Limite de falhas atingido. Encerrando ciclo para reiniciar a sessao."
                )
                return False

def fazer_logout(page) -> None:
    """Desconecta a sessao no ERP (CSW) clicando no botao de shutdown (barra lateral)."""
    logger.debug("Tentando fazer logout no ERP...")

    try:
        botao_sair = page.locator(
            'div.csw_page_sidebar_item:has(i.shutdown.icon)'
        ).first
        botao_sair.wait_for(state="visible", timeout=15000)
        botao_sair.click(timeout=10000)
        page.wait_for_timeout(1000)

        # Confirma a saida no popup ("Sim")
        botao_confirmar = page.locator(
            'button.cswFormButton:has(i.check.circle.outline.icon):has-text("Sim")'
        ).first
        botao_confirmar.wait_for(state="visible", timeout=15000)
        botao_confirmar.click(timeout=10000)
        page.wait_for_timeout(2000)

        logger.info("Logout no ERP realizado com sucesso.")

    except Exception as exc:
        logger.warning("Nao foi possivel fazer logout no ERP: %s", exc)

def preencher_campo(page, selector: str, valor: str, descricao: str) -> None:
    """Foca o campo, limpa qualquer conteudo salvo e digita o valor.

    Evita o problema de o navegador manter o login anterior no campo
    (perfil persistente), o que faria o texto concatenar (ex.: 'loginlogin').
    """
    campo = page.locator(selector)
    campo.wait_for(state="visible")
    campo.click()

    atual = campo.input_value()
    if atual:
        logger.debug("Campo '%s' ja tinha conteudo (%r). Limpando...", descricao, atual)
        campo.fill("")  # limpa o valor salvo antes de digitar

    page.keyboard.type(valor)

def fazer_login(page) -> None:
    logger.debug("Navegando para %s", CSW_URL)
    page.goto(CSW_URL, wait_until="networkidle", timeout=300000)

    logger.debug("Aguardando campo de usuário...")
    preencher_campo(page, SELECTOR_USER, CSW_USER, "usuário")

    logger.debug("Aguardando campo de senha...")
    preencher_campo(page, SELECTOR_PASS, CSW_PASS, "senha")

    button = page.locator(SELECTOR_BUTTON)
    button.wait_for(state="visible", timeout=30000)

    # espera botão habilitar
    logger.debug("Aguardando botão de login habilitar...")
    for _ in range(50):  # ~10 segundos
        if not button.is_disabled():
            break
        page.wait_for_timeout(200)

    if button.is_disabled():
        logger.error("Botão de login não habilitou após o tempo de espera.")
        raise RuntimeError("Botão de login não habilitou.")

    button.click()
    logger.debug("Botão de login clicado, aguardando carregamento...")

    page.wait_for_load_state("networkidle", timeout=120000)

    print("Login realizado com sucesso.")
    logger.info("Login realizado com sucesso.")

def interagir_csw(page,codigo_rotina: str, data_inicial: str, data_final: str) -> str:
    print("Inicio de interação com CSW")
    logger.info("Início de interação com CSW (rotina=%s)", codigo_rotina)

    page.wait_for_timeout(1000)
    page.locator("body").click()
    page.keyboard.press("Escape")

    logger.debug("Clicando no item da barra lateral...")
    sidebar_item = page.locator('#root div.csw_page_sidebar_item').nth(4)
    sidebar_item.wait_for(state="visible")
    sidebar_item.click()

    tempo_espera(3)

    logger.debug("Digitando código da rotina: %s", codigo_rotina)
    page.keyboard.type(codigo_rotina)
    tempo_espera(1)
    pressiona_tecla_e_espera(page,"Enter")

    tempo_espera(2)
    logger.debug("Digitando data inicial: %s", data_inicial)
    page.keyboard.type(data_inicial)
    pressiona_tecla_e_espera(page,"Enter")

    logger.debug("Digitando data final: %s", data_final)
    page.keyboard.type(data_final)
    pressiona_tecla_e_espera(page,"Enter")

    pressiona_tecla_e_espera(page,"Enter")

    logger.debug("Descendo 2 posições na lista...")
    for contagem in range(2):
        pressiona_tecla_e_espera(page,"ArrowDown")

    pressiona_tecla_e_espera(page,"Enter")

    # Este Enter marca os filtros "Aberto" e "Faturado". Sem ele o painel
    # chega com os dois desmarcados e desmarcar_faturado nao tem o que fazer.
    pressiona_tecla_e_espera(page,"Enter")

    # Desmarca o filtro "Faturado" antes de consultar
    desmarcar_faturado(page)

    tempo_espera(2)
    # Dispara a consulta inicial
    clicar_consultar(page)

    logger.debug("Aguardando 20s pelo carregamento do relatório...")
    tempo_espera(20)
