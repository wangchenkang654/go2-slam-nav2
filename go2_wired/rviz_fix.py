"""WSLg: bind the indexed texture and palette to different units in a private RViz overlay."""
from pathlib import Path
import shutil
root=Path(__file__).resolve().parent/'runtime'/'graphics'
src=Path('/opt/ros/humble/share/rviz_rendering')
dest=root/'share/rviz_rendering'
marker=root/'share/ament_index/resource_index/packages/rviz_rendering'
if not marker.exists():
    shutil.copytree(src,dest,dirs_exist_ok=True)
    frag=dest/'ogre_media/materials/glsl120/indexed_8bit_image.frag'
    s=frag.read_text()
    assert 'uniform sampler1D palette;' in s
    frag.write_text(s.replace('#version 120','#version 420 compatibility').replace('uniform sampler1D palette;', 'layout(binding=1) uniform sampler1D palette;'))
    marker.parent.mkdir(exist_ok=True,parents=True)
    marker.touch()
