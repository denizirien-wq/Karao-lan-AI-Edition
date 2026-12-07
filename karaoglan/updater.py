from __future__ import annotations
import json, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path

OWNER = "denizirien-wq"
REPO = "Karao-lan-AI-Edition"
BRANCH = "main"

def check_for_updates(root: Path):
    url = f"https://api.github.com/repos/{OWNER}/{REPO}/commits/{BRANCH}"
    req = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json","User-Agent":"HUNHAX-Karaoglan-Updater"})
    with urllib.request.urlopen(req, timeout=25) as response:
        remote = json.loads(response.read().decode("utf-8"))["sha"]
    marker = Path(root) / ".karaoglan_commit"
    local = marker.read_text(encoding="utf-8").strip() if marker.exists() else ""
    return local != remote, remote, ("Yeni sürüm bulundu: " + remote[:7]) if local != remote else "Karaoğlan güncel."

def start_update(root: Path, commit_sha: str, parent_pid: int, python_exe: str):
    root = str(Path(root).resolve())
    helper = r'''import os,sys,time,shutil,zipfile,tempfile,urllib.request,subprocess
root,commit,pid,python=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]
logfile=os.path.join(root,"karaoglan-update.log")
def log(s):
 with open(logfile,"a",encoding="utf-8") as f:f.write(s+"\\n")
def get(url):
 req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"HUNHAX-Karaoglan-Updater"})
 with urllib.request.urlopen(req,timeout=60) as r:return r.read()
try:
 for _ in range(90):
  try: os.kill(pid,0)
  except OSError: break
  time.sleep(1)
 else: raise RuntimeError("Uygulama kapanmadı.")
 data=get("https://api.github.com/repos/denizirien-wq/Karao-lan-AI-Edition/zipball/main")
 work=tempfile.mkdtemp(prefix="karaoglan-update-"); zpath=os.path.join(work,"src.zip")
 open(zpath,"wb").write(data)
 with zipfile.ZipFile(zpath) as z:
  prefix=z.namelist()[0].split("/")[0]; z.extractall(os.path.join(work,"src"))
 source=os.path.join(work,"src",prefix); package=os.path.join(source,"karaoglan")
 if not os.path.isdir(package): raise RuntimeError("Arşivde karaoglan klasörü yok.")
 target=os.path.join(root,"karaoglan"); backup=os.path.join(root,".karaoglan-update-backup")
 if os.path.exists(backup):shutil.rmtree(backup)
 if os.path.exists(target):shutil.copytree(target,backup)
 if os.path.exists(target):shutil.rmtree(target)
 shutil.copytree(package,target)
 reqsrc=os.path.join(source,"requirements.txt")
 if os.path.isfile(reqsrc):
  shutil.copy2(reqsrc,os.path.join(root,"requirements.txt"))
  result=subprocess.run([python,"-m","pip","install","-r",os.path.join(root,"requirements.txt")],cwd=root,capture_output=True,text=True)
  if result.returncode:log("Paket kurulum uyarısı: "+(result.stderr or result.stdout)[-2500:])
 open(os.path.join(root,".karaoglan_commit"),"w",encoding="utf-8").write(commit+"\\n")
 log("Güncelleme tamamlandı: "+commit)
 subprocess.Popen([python,"-m","karaoglan.app"],cwd=root,close_fds=True)
except Exception as e:
 log("GÜNCELLEME HATASI: "+repr(e))
 try:
  backup=os.path.join(root,".karaoglan-update-backup"); target=os.path.join(root,"karaoglan")
  if os.path.isdir(backup):
   if os.path.exists(target):shutil.rmtree(target)
   shutil.copytree(backup,target)
 except Exception as rollback:log("GERİ ALMA HATASI: "+repr(rollback))
'''
    fd, script_path = tempfile.mkstemp(prefix="karaoglan_update_", suffix=".py")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(helper)
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen([sys.executable, script_path, root, commit_sha, str(parent_pid), python_exe],
                     cwd=root, creationflags=flags, close_fds=True)
