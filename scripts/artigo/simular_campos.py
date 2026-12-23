"""Item F: quatro simulações v2 com monitores de campo (planos xz em y=0 e xy na meia altura) em n = 1,40."""
import sys, json
from pathlib import Path
import tidy3d as td
from tidy3d import web
from nanossensor.simulacao import montar_simulacao_v2, geometria_v2, carregar_chave, NM

raiz = Path.cwd(); pasta = raiz / "simulacoes" / "campos"; pasta.mkdir(parents=True, exist_ok=True)
assert carregar_chave(raiz), "sem chave do Tidy3D"
N = 1.40
ALVOS = {"r60_h170": (60, 170, [647]), "r70_h170": (70, 170, [665]),
         "r70_h110": (70, 110, [633, 744]), "r140_h130": (140, 130, [735, 1154])}
sims = {}
for nome, (r, h, lams) in ALVOS.items():
    base = montar_simulacao_v2(r, h, N)
    lat = geometria_v2(r, h)["scat"][0] * NM; z0, z1 = geometria_v2(r, h)["scat"][1:]
    fr = [td.C_0 / (l * NM) for l in lams]
    mon = [td.FieldMonitor(center=(0, 0, 0.5 * (z0 + z1) * NM), size=(2 * lat, 0, (z1 - z0) * NM), freqs=fr,
                           fields=["Ex", "Ey", "Ez"], name="campo_xz"),
           td.FieldMonitor(center=(0, 0, 0.5 * h * NM), size=(2 * lat, 2 * lat, 0), freqs=fr,
                           fields=["Ex", "Ey", "Ez"], name="campo_xy")]
    sims[nome] = base.updated_copy(monitors=list(base.monitors) + mon)
    sims[nome].to_file(str(pasta / f"{nome}.json"))
modo = sys.argv[1] if len(sys.argv) > 1 else "estimar"
batch = web.Batch(simulations=sims, folder_name="nanossensor_campos", verbose=False)
if modo == "estimar":
    print("custo estimado (FC):", batch.estimate_cost())
else:
    est = batch.estimate_cost(); print("custo estimado (FC):", est)
    if est is None or est > 0.5:
        sys.exit("custo acima do limite combinado (0,5 FC); nada enviado")
    res = batch.run(path_dir=str(pasta / "hdf5"))
    info = {n: {"task_id": batch.jobs[n].task_id, "custo_real": web.real_cost(batch.jobs[n].task_id)} for n in sims}
    (pasta / "tarefas.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))
