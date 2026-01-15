import pandas as pd

# =========================
# PARÂMETROS
# =========================
CSV_FILE = "nasdaq100_latest_raw_data.csv"   # <-- mete aqui o nome certo do teu ficheiro
TICKERS = ["CSCO", "TSLA"]          # empresas a comparar
START_YEAR = 2010                   # primeiro ano a mostrar
END_YEAR = 2025                     # último ano a mostrar
BASE_YEAR = 2010                    # ano em que investes 1000€
INITIAL_INVESTMENT = 1000.0
OUTPUT_FILE = "CISCO_vs_tesla.csv"



# =========================
# 1. CARREGAR DADOS
# =========================
print(f"📂 A carregar ficheiro: {CSV_FILE}")
df = pd.read_csv(CSV_FILE)

required_cols = {"Date", "Company", "Adj_Close"}
if not required_cols.issubset(df.columns):
    raise ValueError(
        f"Faltam colunas no CSV. Esperava pelo menos: {required_cols}, "
        f"mas tenho: {df.columns.tolist()}"
    )

# =========================
# 2. FILTRAR EMPRESAS E ANOS
# =========================
df2 = df[df["Company"].isin(TICKERS)].copy()
if df2.empty:
    raise ValueError(f"Nenhuma linha encontrada para {TICKERS}. Verifica a coluna 'Company'.")

df2["Date"] = pd.to_datetime(df2["Date"], utc=True)
df2["Year"] = df2["Date"].dt.year

df2 = df2[(df2["Year"] >= START_YEAR) & (df2["Year"] <= END_YEAR)].copy()
if df2.empty:
    raise ValueError("Não há dados no intervalo de anos selecionado.")

# =========================
# 3. MÁXIMO ANUAL (ATÉ 2024) + VALOR ATUAL PARA 2025
# =========================

# Até 2024 → máximo anual de Adj_Close
df_before_2025 = df2[df2["Year"] < END_YEAR]
yearly_max = (
    df_before_2025
    .groupby(["Company", "Year"])["Adj_Close"]
    .max()
    .reset_index()
)

# Para 2025 → último valor disponível
df_last_year = df2[df2["Year"] == END_YEAR]
if not df_last_year.empty:
    last_vals = (
        df_last_year
        .sort_values("Date")
        .groupby("Company")
        .tail(1)[["Company", "Year", "Adj_Close"]]
    )
    last_vals["Year"] = END_YEAR
    yearly_max = pd.concat([yearly_max, last_vals], ignore_index=True)

yearly_max = yearly_max.sort_values(["Company", "Year"])

print("\nMáximos / último valor por ano:")
print(yearly_max.head(10))

# =========================
# 4. PIVOT PARA TABELA DE PREÇOS (EMPRESA x ANO)
# =========================
price_table = yearly_max.pivot(index="Company", columns="Year", values="Adj_Close")

# garantir ordem dos anos
years = [y for y in price_table.columns if START_YEAR <= y <= END_YEAR]
price_table = price_table[years]

print("\nTabela de preços anuais (Adj_Close):")
print(price_table)

# =========================
# 5. CALCULAR O VALOR DO INVESTIMENTO ANO A ANO (COMPOSTO)
# =========================

compounded = pd.DataFrame(index=price_table.index, columns=price_table.columns, dtype=float)

# 2012 = 1000€ para todos
if BASE_YEAR not in price_table.columns:
    raise ValueError(f"BASE_YEAR {BASE_YEAR} não existe nas colunas {price_table.columns.tolist()}")

compounded[BASE_YEAR] = INITIAL_INVESTMENT

# anos seguintes
sorted_years = sorted(price_table.columns)
base_idx = sorted_years.index(BASE_YEAR)

for i in range(base_idx + 1, len(sorted_years)):
    year = sorted_years[i]
    prev_year = sorted_years[i - 1]

    # fator de crescimento = preço_ano / preço_ano_anterior
    growth_factor = price_table[year] / price_table[prev_year]

    compounded[year] = compounded[prev_year] * growth_factor

print("\nValores compostos (1000€ em 2012, evoluindo ano a ano):")
print(compounded)

compounded.index.name = "Company"

# =========================
# 6. EXPORTAR PARA CSV
# =========================
compounded.to_csv(OUTPUT_FILE)
print(f"\n✅ CSV gravado em: {OUTPUT_FILE}")
