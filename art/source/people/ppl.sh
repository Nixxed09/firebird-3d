cd /c/FBExport/w; B="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
go(){ nice -n 19 "$B" -b --python $1 -- $2 $3 2>&1 | grep --line-buffered -E "FB_|Error|line [0-9]+" ; }
for w in "$@"; do while [ ! -f ppl/high_$w.blend ]; do sleep 5; done; sleep 20
 S=2048; case $w in firebird|titan) S=4096;; esac
 echo "== $w $(date +%T)"; go mesh_ppl.py $w $S; go finish_ppl.py $w; go movie_ppl.py ${w^}; done; echo "done $(date +%T)"
