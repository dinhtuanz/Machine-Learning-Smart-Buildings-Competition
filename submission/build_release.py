"""Create deterministic offline source packages and Kaggle notebooks."""

import argparse
import ast
import hashlib
import html
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["smart_buildings/baselines/pid.py", "smart_buildings/baselines/pid_plus.py",
           "smart_buildings/baselines/transfer_policy.py"]


class CompactSource(ast.NodeTransformer):
    def _body(self, node):
        self.generic_visit(node)
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value,ast.Constant) and isinstance(node.body[0].value.value,str):
            node.body.pop(0)
        if not node.body:
            node.body.append(ast.Pass())
        return node

    visit_Module = _body
    visit_ClassDef = _body
    visit_FunctionDef = _body

    def visit_ImportFrom(self,node):
        if node.module and node.module.startswith("smart_buildings.baselines"):
            return None
        return node

    def visit_ClassDef(self,node):
        node=self._body(node)
        if node.name=="TransferPolicy":
            node.name="TeamController"
        return node


def compact_source():
    chunks=[]
    for relative in SOURCES:
        tree=CompactSource().visit(ast.parse((ROOT / relative).read_text(encoding="utf-8")))
        ast.fix_missing_locations(tree)
        chunks.append(ast.unparse(tree))
    header = "# Adapted from the official Smart Buildings starter-kit (Apache-2.0).\n"
    header += "# Changes: optional schedule preconditioning and per-AHU fan-pressure reset.\n"
    return header + "\n\n".join(chunks) + "\n"


def notebook(preset,source):
    setup='''from pathlib import Path
import sys

roots = [Path('/kaggle/input/competitions/neurips-2026-smart-buildings'),
         Path('/kaggle/input/neurips-2026-smart-buildings')]
data_root = next((p for p in roots if (p / 'kaggle_evaluation/smart_buildings_inference_server.py').is_file()), None)
if data_root is None:
    raise FileNotFoundError('Smart Buildings Competition input is not attached.')
sys.path.insert(0, str(data_root))
sys.path.insert(0, str(data_root / 'kaggle_evaluation'))
from kaggle_evaluation import smart_buildings_inference_server
'''
    adapter=f'''class TransferPolicy(smart_buildings_inference_server.Policy):
    def __init__(self, building_meta_data, action_spec):
        super().__init__(building_meta_data, action_spec)
        self.controller = TeamController(building_meta_data, action_spec, preset={preset!r})

    def get_action(self, obs):
        return self.controller.get_action(obs)
'''
    runner='''smart_buildings_inference_server.SmartBuildingsInferenceServer(TransferPolicy).run(
    competition_data_folder=str(data_root),
)
'''
    def cell(kind,source,id):
        c={"cell_type":kind,"id":id,"metadata":{},"source":source.splitlines(keepends=True)}
        if kind=="code":c.update(execution_count=None,outputs=[])
        return c
    license_text=html.escape((ROOT / "NOTICE").read_text(encoding="utf-8") + "\n" + (ROOT / "LICENSE").read_text(encoding="utf-8"))
    doc={"nbformat":4,"nbformat_minor":5,"metadata":{
        "kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
        "language_info":{"name":"python","version":"3.12"}},"cells":[
        cell("markdown",f"# Smart Buildings HVAC Controller\n\nConfiguration: `{preset}`. Based on the official Smart Buildings PID water controller.\n","title"),
        cell("code",setup,"competition"),cell("code",source,"controller"),
        cell("code",adapter,"policy"),cell("code",runner,"inference"),
        cell("markdown","<details><summary>Source and license</summary>\n\n"
             + "[Starter kit](https://github.com/smart-buildings-2026/starter-kit) | "
             + "[Inference template](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook)\n\n<pre>"
             + license_text + "</pre>\n</details>\n","license")
    ]}
    return doc,"\n\n".join([setup,source,adapter,runner])


def build(preset,output_dir):
    from smart_buildings.baselines.transfer_policy import TransferPolicy
    from smart_buildings.baselines.pid import PIDPolicy
    from smart_buildings.team_eval import digest
    import inspect
    if preset not in TransferPolicy.PRESETS:
        raise ValueError(f"Unknown preset: {preset}")
    source=compact_source()
    doc,python=notebook(preset,source)
    config={"preset":preset,**TransferPolicy.PRESETS[preset]}
    config.update({key:getattr(TransferPolicy,key) for key in (
        "RESET_FULL_K","RESET_EFFORT_WEIGHT","RESET_EFFORT_QUANTILE","RESET_DEADBAND_K",
        "RESET_INTEGRAL_GAIN","RESET_INTEGRAL_DECAY","REHEAT_FULL_K",
        "FAN_FLOOR_PA","FAN_RAISE_PA","FAN_LOWER_PA","FAN_RAISE_STEPS","FAN_LOWER_STEPS",
        "USE_SENSOR_BAND","USE_WORST_ZONE")})
    config.update({name:param.default for name,param in inspect.signature(PIDPolicy.__init__).parameters.items()
                   if param.default is not inspect.Parameter.empty})
    payload={"controller.py":source.encode(),"LICENSE":(ROOT / "LICENSE").read_bytes(),
             "NOTICE":(ROOT / "NOTICE").read_bytes(),
             "config.json":(json.dumps(config,sort_keys=True)+"\n").encode()}
    contract=ROOT / "submission/kaggle_contract.json"
    manifest={"schema_version":1,"preset":preset,"config":config,
              "builder_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "policy_sha256":digest([ROOT / p for p in SOURCES]),
              "contract_sha256":hashlib.sha256(contract.read_bytes()).hexdigest() if contract.exists() else None,
              "files":{name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(payload.items())},
              "dependencies":["numpy (Kaggle runtime)","official competition inference server (competition input)"],
              "selection_level":"pilot-screen-only", "kaggle_score":None}
    out=Path(output_dir)
    out.mkdir(parents=True,exist_ok=True)
    archive=out / "code.zip"
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,raw in sorted(payload.items()):
            info=zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o644 << 16
            z.writestr(info,raw)
    manifest["code_zip_sha256"]=hashlib.sha256(archive.read_bytes()).hexdigest()
    nb=out / "smart-buildings.ipynb"
    nb.write_text(json.dumps(doc,ensure_ascii=False,indent=1)+"\n",encoding="utf-8",newline="\n")
    manifest["notebook_sha256"]=hashlib.sha256(nb.read_bytes()).hexdigest()
    (out / "smart-buildings.py").write_text(python,encoding="utf-8",newline="\n")
    (out / "release_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8",newline="\n")
    (out / "code.zip.sha256").write_text(manifest["code_zip_sha256"]+"  code.zip\n",encoding="utf-8")
    print(json.dumps({"directory":str(out),"preset":preset,"sha256":manifest["code_zip_sha256"]}))
    return manifest


if __name__=="__main__":
    import sys
    sys.path.insert(0,str(ROOT))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset",required=True)
    parser.add_argument("--output-dir",required=True)
    args=parser.parse_args()
    build(args.preset,args.output_dir)
