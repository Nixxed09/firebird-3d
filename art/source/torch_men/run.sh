B="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"; cd /c/FBExport/w
for s in "$@"; do nice -n 19 "$B" -b --python C:/FBExport/w/$s 2>&1 | grep --line-buffered -E "FB_|Error|line [0-9]+" | grep --line-buffered -v FBXElem | cut -c1-260; done
