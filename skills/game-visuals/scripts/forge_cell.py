"""Bind a static prop cut from a nonuniform chroma-key atlas to its approved source."""
from PIL import Image
from forge_media import require


def check(master, sheet, rect, options):
    require(options['cycle']=='none' and options['rows']==options['cols']==1
            and options['role']=='prop' and options['background']=='chroma_key'
            and options['key']=='green', 'one isolated green-key prop per region')
    require(isinstance(rect,list) and len(rect)==4 and all(type(v) is int for v in rect),
            'invalid atlas rectangle')
    x,y,r,b = rect
    with Image.open(master) as original, Image.open(sheet) as cell:
        require(0<=x<r<=original.width and 0<=y<b<=original.height
                and original.mode==cell.mode=='RGB' and original.format==cell.format=='PNG'
                and cell.size==(r-x,b-y) and original.crop(rect).tobytes()==cell.tobytes(),
                'atlas cell was altered or moved')
        # Test a complete gutter on all sides before running strict spill and slice checks.
        w,h = cell.size
        for edge in ((0,0,w,3),(0,h-3,w,h),(0,0,3,h),(w-3,0,w,h)):
            band = cell.crop(edge)
            pixels = band.get_flattened_data() if hasattr(band,'get_flattened_data') else band.getdata()
            require(all(g>max(red,blue)+40 for red,g,blue in pixels),
                    'prop crosses the atlas gutter')
