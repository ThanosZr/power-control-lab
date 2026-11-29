"""Right-handed active rigid placements, millimetres and XYZW unit quaternions."""
import math

LIMIT_MM = 100_000


def vector(value, size, limit):
    if (not isinstance(value, list) or len(value) != size or
            any(type(v) not in (int, float) or abs(v) > limit or not math.isfinite(v) for v in value)):
        raise ValueError(f'Expected {size} finite numeric components in ±{limit}')
    return tuple(float(v) for v in value)


def validate_transform(value):
    if not isinstance(value, dict) or set(value) != {'translation_mm', 'quaternion_xyzw'}:
        raise ValueError('Expected translation_mm and quaternion_xyzw only')
    t = vector(value['translation_mm'], 3, LIMIT_MM)
    if math.hypot(*t)>LIMIT_MM*(1+1e-12):
        raise ValueError('Translation norm exceeds 100000 mm')
    q = vector(value['quaternion_xyzw'], 4, 1.000000001)
    n = math.hypot(*q)
    if abs(n-1) > 1e-9:
        raise ValueError('Quaternion must have unit norm (no scaling/shear)')
    # Normalize only tolerated rounding error; never silently repair an invalid pose.
    return t, tuple(v/n for v in q)


def identity():
    return {'translation_mm': [0, 0, 0], 'quaternion_xyzw': [0, 0, 0, 1]}


def rotate(q, p):
    x,y,z,w = q
    a,b,c = p
    u,v,s = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a)
    return (a+w*u+y*s-z*v, b+w*v+z*u-x*s, c+w*s+x*v-y*u)


def transform_point(transform, p):
    t,q = validate_transform(transform)
    return [a+b for a,b in zip(rotate(q,p),t)]


def multiply(a, b):
    x,y,z,w = a; i,j,k,s = b
    q = (w*i+x*s+y*k-z*j, w*j-x*k+y*s+z*i,
         w*k+x*j-y*i+z*s, w*s-x*i-y*j-z*k)
    n = math.hypot(*q)
    return [v/n for v in q]


def compose(parent, local):
    """World-from-local = world-from-parent @ parent-from-local."""
    pt,pq = validate_transform(parent); lt,lq = validate_transform(local)
    result = {'translation_mm':[a+b for a,b in zip(pt,rotate(pq,lt))],
              'quaternion_xyzw':multiply(pq,lq)}
    validate_transform(result)
    return result


def inverse(transform):
    t,q = validate_transform(transform)
    iq = [-q[0],-q[1],-q[2],q[3]]
    result = {'translation_mm':list(rotate(iq,tuple(-v for v in t))), 'quaternion_xyzw':iq}
    validate_transform(result)
    return result


def matrix(transform):
    """Column-major 4×4, for column vectors, directly usable in WebGL."""
    t,q = validate_transform(transform)
    columns = [rotate(q,p) for p in ((1,0,0),(0,1,0),(0,0,1))]
    return [v for col in columns for v in (*col,0.)] + [*t,1.]
