import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", app_title="CCSV tactical accuracy")


@app.cell
def _():
    import altair as alt
    import marimo as mo
    import polars as pl

    import tactical_metrics as tm

    records = tm.load()
    return alt, mo, pl, records, tm


@app.cell
def _(mo):
    _title = mo.md("""
    # How often did the favorite win?

    **CCSV · 2026–27** · Each matchup contributes one prediction per available cutoff.
    The same teams appear repeatedly. Opening scores are reconstructed from the prior
    day's roster. In-week scores use the captured standings. See
    `docs/tactical-accuracy.md` for data coverage and scoring.
    """)
    stage = mo.ui.radio(
        {"In-week": "live", "Opening": "opening"}, value="In-week", inline=True
    )
    method = mo.ui.dropdown(
        {
            "Tactical": "tactical",
            "Availability experiment": "adjusted",
            "Strategic at cutoff": "strategic",
            "Strategic at opening": "preweek",
            "Current leader": "leader",
            "Coin flip": "coin",
        },
        value="Tactical",
        label="Forecast",
    )
    mo.vstack([_title, mo.hstack([stage, method], justify="start")])
    return method, stage


@app.cell
def _(method, mo, records, stage, tm):
    model = method.value
    rows = [r for r in records if r["stage"] == stage.value]
    games = [r for r in rows if r["target"] == "matchup"]
    cats = [r for r in rows if r["target"] != "matchup"]
    _g = tm.summarize(games, model)
    _c = tm.summarize(cats, model)
    mo.hstack(
        [
            mo.stat(
                label=f"Winner · {_g['decided']} decisions",
                value=f"{_g['accuracy']:.1%}",
            ),
            mo.stat(label="Matchup Brier", value=f"{_g['brier']:.3f}"),
            mo.stat(label="Category accuracy", value=f"{_c['accuracy']:.1%}"),
            mo.stat(
                label="Category wins MAE", value=f"{tm.category_mae(rows, model):.2f}"
            ),
        ]
    )
    return cats, games, model


@app.cell
def _(alt, cats, games, mo, model, pl, tm):
    _data = []
    for _name, _part in [("Matchups", games), ("Categories", cats)]:
        for _date, _group in tm.groups(_part, lambda r: r["cutoff"]).items():
            _data.append(
                {"cutoff": _date, "level": _name, **tm.summarize(_group, model)}
            )
    _chart = (
        alt.Chart(pl.DataFrame(_data))
        .mark_bar()
        .encode(
            x=alt.X(
                "cutoff:O", title="Last day included", axis=alt.Axis(labelAngle=-30)
            ),
            xOffset="level:N",
            y=alt.Y(
                "accuracy:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")
            ),
            color=alt.Color("level:N", scale=alt.Scale(range=["#1C324A", "#CE7955"])),
            tooltip=["cutoff", "level", "decided", "correct", "brier"],
        )
        .properties(title="Accuracy by cutoff", height=210)
    )
    mo.vstack(
        [
            _chart,
            mo.md(
                "Tied results are excluded from accuracy. A tied forecast earns half credit. Lower Brier and MAE are better."
            ),
        ]
    )


@app.cell
def _(alt, cats, games, mo, model, pl, tm):
    _data = [
        {"level": _name, **_bin}
        for _name, _part in [("Matchups", games), ("Categories", cats)]
        for _bin in tm.calibration(_part, model)
    ]
    _diag = (
        alt.Chart(pl.DataFrame({"x": [0.0, 1.0]}))
        .mark_line(strokeDash=[5, 4], color="#888")
        .encode(x="x:Q", y="x:Q")
    )
    _points = (
        alt.Chart(pl.DataFrame(_data))
        .mark_circle()
        .encode(
            x=alt.X("predicted:Q", title="Mean confidence", axis=alt.Axis(format="%")),
            y=alt.Y("observed:Q", title="Observed credit", axis=alt.Axis(format="%")),
            size="n:Q",
            color="level:N",
            tooltip=["level", "bucket", "n", "predicted", "observed"],
        )
    )
    mo.vstack(
        [
            (_diag + _points).properties(height=260, title="Favorite calibration"),
            mo.md(
                "Below the diagonal means overconfidence. Ties count half. Hover for sample sizes."
            ),
        ]
    )


@app.cell
def _(alt, cats, model, pl, tm):
    _data = [
        {"date": _key[0], "category": _key[1], **tm.summarize(_part, model)}
        for _key, _part in tm.groups(cats, lambda r: (r["cutoff"], r["target"])).items()
    ]
    alt.Chart(pl.DataFrame(_data)).mark_rect().encode(
        x=alt.X("date:O", axis=alt.Axis(labelAngle=-30)),
        y="category:N",
        color=alt.Color("brier:Q", scale=alt.Scale(scheme="oranges", domainMin=0)),
        tooltip=["date", "category", "decided", "accuracy", "brier"],
    ).properties(title="Category errors · darker means worse", height=250)


if __name__ == "__main__":
    app.run()
