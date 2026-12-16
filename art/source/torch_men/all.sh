cd /c/FBExport/w; bash run.sh torchman.py skin.py; for w in torch rifle; do echo $w > who.txt; bash run.sh scene.py; done; bash run.sh hero.py; python cmp.py
