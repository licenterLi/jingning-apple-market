import json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
os.chdir(ROOT/'backend')
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.entities import AdministrativeSource, Township
src=ROOT/'jingninggeojson'/'json.json'
data=json.loads(src.read_text(encoding='utf-8'))
assert data.get('type')=='FeatureCollection'
with SessionLocal() as db:
 towns=list(db.scalars(select(Township).where(Township.status=='verified')))
 by_prefix={}
 for town in towns: by_prefix.setdefault(town.name[:2],[]).append(town)
 updates=[]; skipped=[]; seen=set()
 for idx,feature in enumerate(data.get('features',[]),1):
  props=feature.get('properties') or {}
  name=next((v for v in props.values() if isinstance(v,str) and ('乡' in v or '镇' in v or '街道' in v)), '')
  hits=by_prefix.get(name[:2],[])
  if len(hits)!=1: skipped.append((idx,name,len(hits))); continue
  town=hits[0]
  if town.id in seen: raise RuntimeError(f'duplicate township match: {town.name}')
  seen.add(town.id)
  if feature.get('geometry',{}).get('type') not in ('Polygon','MultiPolygon'): raise RuntimeError(f'bad geometry: {idx}')
  updates.append((town,feature['geometry']))
 if len(updates)!=24 or len(seen)!=len(towns): raise RuntimeError(f'expected unique match for all 24 townships; got {len(updates)}, skipped={skipped}')
 # This source is deliberately marked pending because its original CRS/provenance metadata is absent.
 source=db.scalar(select(AdministrativeSource).where(AdministrativeSource.source_name=='User-provided Jingning township boundaries (GeoJSON preview)'))
 if source is None:
  source=AdministrativeSource(source_name='User-provided Jingning township boundaries (GeoJSON preview)',verification_status='pending',notes='Imported from jingninggeojson/json.json. Matched by first two characters of township names. File has no CRS declaration; coordinate range is consistent with Jingning longitude/latitude and is displayed as an EPSG:4326 preview. Source provenance and exact datum are unverified.')
  db.add(source); db.flush()
 for town,geometry in updates:
  town.geometry_json=json.dumps(geometry,ensure_ascii=False,separators=(',',':'))
  town.source_id=source.id
 db.commit()
 print(f'Imported preview geometries: {len(updates)}; skipped unmatched features: {skipped}; source status: pending')
 print('Matched townships: '+', '.join(t.name for t,_ in updates))
