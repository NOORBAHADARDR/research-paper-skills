"""Editable scientific SVG labels. Import from a plotting script."""
from math import isfinite
from xml.sax.saxutils import escape
from check_notation import parts


def label(value, size):
    """A string or a list of (string, italic) segments. Place the result inside one text element."""
    if not isfinite(size) or size <= 0:
        raise ValueError('Use a positive font size')
    items=[(value,False)] if isinstance(value,str) else value
    result=[]
    previous=0
    for text,italic in items:
        for s,role in parts(text):
            offset = {'':0, 'sub':.22, 'super':-.38}[role]*size
            delta = offset-previous
            font = size*(.75 if role else 1)
            if role or previous or italic:
                style=' font-style="italic"' if italic and not role else ''
                result.append(f'<tspan data-script="{role or "base"}" dy="{delta:.6f}" font-size="{font:.6f}"{style}>{escape(s)}</tspan>')
            else:
                result.append(escape(s))
            previous=offset
    return ''.join(result)
