"""Dashboard Streamlit dos índices econômicos brasileiros (IPCA, IPCA-15, IGP-M, IPC-Fipe, IPA-DI)."""

from __future__ import annotations

import base64
from datetime import date, datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.bcb_indices import cache_store, config, data_service
from src.bcb_indices.models import CacheData

# Cores categóricas fixas por índice (paleta validada — ver skill de dataviz).
# Cada índice sempre usa a mesma cor em todo o app; a ordem nunca é reciclada.
INDICE_COLORS = {
    "IPCA": "#2a78d6",     # blue
    "IPCA15": "#eb6834",   # orange
    "IGPM": "#1baf7a",     # aqua
    "IPCFIPE": "#eda100",  # yellow
    "IPADI": "#e87ba4",    # magenta
}

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"
FAVICON_PATH = Path(__file__).parent / "assets" / "favicon.png"

ORG_LOGOS = {
    "IPCA": "ibge.png",
    "IPCA15": "ibge.png",
    "IGPM": "fgv.png",
    "IPCFIPE": "fipe.png",
    "IPADI": "fgv.png",
}

st.set_page_config(
    page_title="Índices Econômicos BR",
    page_icon=str(FAVICON_PATH) if FAVICON_PATH.exists() else "📊",
    layout="wide",
)


@st.cache_data
def _logo_base64() -> str:
    return base64.b64encode(LOGO_PATH.read_bytes()).decode()


@st.cache_data
def _org_logo_base64(filename: str) -> str:
    return base64.b64encode((Path(__file__).parent / "assets" / filename).read_bytes()).decode()


def render_logo_header() -> None:
    if not LOGO_PATH.exists():
        return
    st.markdown(
        f"""
        <div style="background-color:#0f2a1e;padding:1rem 1.5rem;border-radius:8px;
                    display:flex;align-items:center;gap:1rem;margin-bottom:1rem;">
            <img src="data:image/png;base64,{_logo_base64()}" style="height:56px;">
            <span style="color:#ffffff;font-size:1.6rem;font-weight:600;">Índices Econômicos Brasileiros</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_timestamp(dt: datetime | None) -> str:
    return dt.strftime("%d/%m/%Y %H:%M") if dt else "nunca"


_MESES_ABREV = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def format_mes_referencia(d: date) -> str:
    return f"{_MESES_ABREV[d.month - 1]}/{d.year % 100:02d}"


def render_header(cache: CacheData) -> None:
    st.caption("IPCA · IPCA-15 · IGP-M · IPC-Fipe · IPA-DI — fonte: API SGS/Banco Central do Brasil")

    col_status, col_button = st.columns([4, 1])
    with col_status:
        stale = cache_store.is_stale(cache)
        if cache.last_success is None:
            st.warning("Nenhum dado carregado ainda. Clique em **Atualizar agora**.")
        elif stale:
            st.warning(
                f"Última atualização bem-sucedida: {format_timestamp(cache.last_success)} "
                "— os dados podem estar desatualizados (verifique se a tarefa agendada está rodando)."
            )
        else:
            st.success(f"Última atualização: {format_timestamp(cache.last_success)}")
    with col_button:
        if st.button("Atualizar agora", width="stretch"):
            with st.spinner("Buscando dados na API do Banco Central..."):
                report = data_service.refresh_all()
            if report.failed:
                st.toast(f"{len(report.ok)} ok, {len(report.failed)} falharam", icon="⚠️")
            else:
                st.toast(f"Todos os {len(report.ok)} índices atualizados com sucesso", icon="✅")
            st.rerun()

    for key, entry in cache.series.items():
        if entry.fetch_status == "error":
            st.warning(
                f"**{entry.label}**: usando último dado em cache "
                f"({format_timestamp(entry.fetched_at)}). Erro na última tentativa: {entry.fetch_error}"
            )


def render_accumulated_panel(cache: CacheData) -> None:
    st.subheader("Acumulado em 12 meses")
    cols = st.columns(len(config.INDICES))
    for col, (key, cfg) in zip(cols, config.INDICES.items()):
        entry = cache.series.get(key)
        current = entry.accumulated_12m_current if entry else None
        previous = entry.accumulated_12m_previous if entry else None
        delta = None
        if current is not None and previous is not None:
            delta = f"{current.value - previous.value:+.2f} p.p."
        texto_label = f"{format_mes_referencia(current.date)} · {cfg.label}" if current else cfg.label

        with col:
            logo_file = ORG_LOGOS.get(key)
            if logo_file:
                st.markdown(
                    f'<div style="font-size:0.8rem;color:#808495;margin-bottom:2px;">'
                    f'<img src="data:image/png;base64,{_org_logo_base64(logo_file)}" '
                    f'style="height:14px;vertical-align:middle;margin-right:6px;">'
                    f'{texto_label}</div>',
                    unsafe_allow_html=True,
                )
                st.metric(
                    label=texto_label,
                    value=f"{current.value:.2f}%" if current else "sem dado",
                    delta=delta,
                    label_visibility="collapsed",
                )
            else:
                st.metric(
                    label=texto_label,
                    value=f"{current.value:.2f}%" if current else "sem dado",
                    delta=delta,
                )


def _accumulated_dataframe(cache: CacheData, months: int) -> pd.DataFrame:
    rows = []
    for key, cfg in config.INDICES.items():
        entry = cache.series.get(key)
        if not entry:
            continue
        for point in entry.accumulated_12m[-months:]:
            rows.append({"Índice": cfg.label, "key": key, "Mês": point.date, "Acumulado 12m (%)": point.value})
    return pd.DataFrame(rows)


def render_accumulated_small_multiples(cache: CacheData) -> None:
    df = _accumulated_dataframe(cache, config.MONTHS_DISPLAY_CHART)
    if df.empty:
        st.info("Sem dados de acumulado 12 meses para exibir.")
        return

    cols = st.columns(3)
    for i, (key, cfg) in enumerate(config.INDICES.items()):
        subset = df[df["key"] == key]
        if subset.empty:
            continue
        color = INDICE_COLORS.get(key, "#2a78d6")
        chart = (
            alt.Chart(subset)
            .mark_line(point=alt.OverlayMarkDef(size=40), strokeWidth=2, color=color)
            .encode(
                x=alt.X("Mês:T", title=None, axis=alt.Axis(format="%b/%y", labelColor="#898781", tickColor="#898781")),
                y=alt.Y("Acumulado 12m (%):Q", title=None, axis=alt.Axis(labelColor="#898781", tickColor="#898781")),
                tooltip=[
                    alt.Tooltip("Mês:T", title="Mês", format="%m/%Y"),
                    alt.Tooltip("Acumulado 12m (%):Q", title="Acumulado 12m", format=".2f"),
                ],
            )
            .properties(title=cfg.label, height=220)
        )
        cols[i % 3].altair_chart(chart, width="stretch")


def render_accumulated_table(cache: CacheData) -> None:
    df = _accumulated_dataframe(cache, config.MONTHS_DISPLAY_CHART)
    if df.empty:
        st.info("Sem dados de acumulado 12 meses para exibir.")
        return
    wide = df.pivot(index="Mês", columns="Índice", values="Acumulado 12m (%)").sort_index(ascending=False)
    st.dataframe(wide.style.format("{:.2f}%"), width="stretch")


def _monthly_dataframe(cache: CacheData, months: int) -> pd.DataFrame:
    rows = []
    for key, cfg in config.INDICES.items():
        entry = cache.series.get(key)
        if not entry:
            continue
        for point in entry.monthly[-months:]:
            rows.append({"Índice": cfg.label, "key": key, "Mês": point.date, "Variação (%)": point.value})
    return pd.DataFrame(rows)


def render_monthly_table(cache: CacheData) -> None:
    df = _monthly_dataframe(cache, config.MONTHS_DISPLAY_CHART)
    if df.empty:
        st.info("Sem dados mensais para exibir.")
        return
    wide = df.pivot(index="Mês", columns="Índice", values="Variação (%)").sort_index(ascending=False)
    st.dataframe(wide.style.format("{:.2f}%"), width="stretch")


def render_small_multiples(cache: CacheData) -> None:
    df = _monthly_dataframe(cache, config.MONTHS_DISPLAY_CHART)
    if df.empty:
        st.info("Sem dados mensais para exibir.")
        return

    cols = st.columns(3)
    for i, (key, cfg) in enumerate(config.INDICES.items()):
        subset = df[df["key"] == key]
        if subset.empty:
            continue
        color = INDICE_COLORS.get(key, "#2a78d6")
        chart = (
            alt.Chart(subset)
            .mark_line(point=alt.OverlayMarkDef(size=40), strokeWidth=2, color=color)
            .encode(
                x=alt.X("Mês:T", title=None, axis=alt.Axis(format="%b/%y", labelColor="#898781", tickColor="#898781")),
                y=alt.Y("Variação (%):Q", title=None, axis=alt.Axis(labelColor="#898781", tickColor="#898781")),
                tooltip=[
                    alt.Tooltip("Mês:T", title="Mês", format="%m/%Y"),
                    alt.Tooltip("Variação (%):Q", title="Variação", format=".2f"),
                ],
            )
            .properties(title=cfg.label, height=220)
        )
        cols[i % 3].altair_chart(chart, width="stretch")


def render_comparison(cache: CacheData) -> None:
    st.subheader("Comparar índices")
    options = {cfg.label: key for key, cfg in config.INDICES.items()}
    selected_labels = st.multiselect(
        "Selecione até 2 índices para comparar lado a lado",
        options=list(options.keys()),
        default=[],
        max_selections=2,
    )
    if not selected_labels:
        st.caption("Nenhum índice selecionado.")
        return

    selected_keys = [options[label] for label in selected_labels]
    df = _monthly_dataframe(cache, config.MONTHS_DISPLAY_CHART)
    df = df[df["key"].isin(selected_keys)]
    if df.empty:
        st.info("Sem dados para os índices selecionados.")
        return

    color_scale = alt.Scale(
        domain=[config.INDICES[k].label for k in selected_keys],
        range=[INDICE_COLORS[k] for k in selected_keys],
    )
    dash_scale = alt.Scale(
        domain=[config.INDICES[k].label for k in selected_keys],
        range=[[1, 0], [6, 3]][: len(selected_keys)],
    )
    chart = (
        alt.Chart(df)
        .mark_line(point=alt.OverlayMarkDef(size=50), strokeWidth=2)
        .encode(
            x=alt.X("Mês:T", title="Mês"),
            y=alt.Y("Variação (%):Q", title="Variação mensal (%)"),
            color=alt.Color("Índice:N", scale=color_scale, legend=alt.Legend(title=None)),
            strokeDash=alt.StrokeDash("Índice:N", scale=dash_scale, legend=None),
            tooltip=[
                alt.Tooltip("Índice:N"),
                alt.Tooltip("Mês:T", title="Mês", format="%m/%Y"),
                alt.Tooltip("Variação (%):Q", title="Variação", format=".2f"),
            ],
        )
        .properties(height=320)
    )
    st.altair_chart(chart, width="stretch")


def main() -> None:
    cache = cache_store.load_cache()

    render_logo_header()
    render_header(cache)
    render_accumulated_panel(cache)

    st.divider()
    st.subheader("Acumulado 12 meses (últimos 24 meses)")
    tab_acc_grafico, tab_acc_tabela = st.tabs(["Gráfico", "Tabela"])
    with tab_acc_grafico:
        render_accumulated_small_multiples(cache)
    with tab_acc_tabela:
        render_accumulated_table(cache)

    st.divider()
    st.subheader("Variação mensal (últimos 24 meses)")
    tab_grafico, tab_tabela = st.tabs(["Gráfico", "Tabela"])
    with tab_grafico:
        render_small_multiples(cache)
        st.divider()
        render_comparison(cache)
    with tab_tabela:
        render_monthly_table(cache)

    st.divider()
    st.caption("Desenvolvimento: Renan Antunes")


if __name__ == "__main__":
    main()
