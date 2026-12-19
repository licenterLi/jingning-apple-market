import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { api, type Option } from './api'
import { MapPin } from 'lucide-react'

type FeatureCollection = { type:string; features:Array<{type:string;id:string;properties:{id:string;name:string};geometry:GeoJSON.Geometry}> }
type TownFeature = FeatureCollection['features'][number]
type Bounds = {minX:number;maxX:number;minY:number;maxY:number}

const shapeRings=(geometry:GeoJSON.Geometry):number[][][]=>{const g=geometry as any;return g.type==='Polygon'?g.coordinates:g.type==='MultiPolygon'?g.coordinates.flat():[]}

// Area-weighted centroid of the largest ring, so a price label sits inside its own township.
function ringCentre(geometry:GeoJSON.Geometry):[number,number]|null{
  const rings=shapeRings(geometry); if(!rings.length) return null
  let ring=rings[0],bestArea=0
  for(const r of rings){let a=0;for(let i=0;i<r.length-1;i++){a+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1]}if(Math.abs(a)>bestArea){bestArea=Math.abs(a);ring=r}}
  let area=0,cx=0,cy=0
  for(let i=0;i<ring.length-1;i++){const [x1,y1]=ring[i],[x2,y2]=ring[i+1];const f=x1*y2-x2*y1;area+=f;cx+=(x1+x2)*f;cy+=(y1+y2)*f}
  if(!area||!ring.length){const n=ring.length||1;return [ring.reduce((s,p)=>s+p[0],0)/n,ring.reduce((s,p)=>s+p[1],0)/n]}
  area*=0.5
  return [cx/(6*area),cy/(6*area)]
}

export default function MarketMap(){
  const host = useRef<HTMLDivElement>(null)
  const [empty,setEmpty] = useState(true)
  const [message,setMessage] = useState('正在读取已核验的行政区边界…')
  const [selected,setSelected] = useState<Option|null>(null)
  const [villages,setVillages] = useState<Option[]>([])
  const [villageStats,setVillageStats] = useState<Record<string,{reference_price_fen:number|null;quote_count:number;effective_quote_count:number}>>({})
  const [townshipStat,setTownshipStat] = useState<{reference_price_fen:number|null;quote_count:number;effective_quote_count:number}|null>(null)
  const [loadingVillages,setLoadingVillages] = useState(false)
  useEffect(()=>{
    if(!host.current) return
    const map=L.map(host.current,{scrollWheelZoom:false}).setView([35.5,105.7],8)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'© OpenStreetMap'}).addTo(map)
    let layer:L.GeoJSON|undefined
    api.get<FeatureCollection>('/areas/geojson?level=townships').then(({data})=>{
      if(!data.features.length){setMessage('暂无经核验的乡镇边界。地图底图仅供定位，不代表静宁县行政范围。');return}
      setEmpty(false);setMessage('行政边界来源已核验 · WGS84')
      layer=L.geoJSON(data as GeoJSON.FeatureCollection,{style:{color:'#236b45',weight:2,fillColor:'#8fbd88',fillOpacity:.18},onEachFeature:(feature,shape)=>{const name=feature.properties?.name;if(name)shape.bindTooltip(name,{sticky:true});shape.on('click',()=>{const id=String(feature.id||feature.properties?.id||'');if(!id)return;setSelected({id,name});setLoadingVillages(true);Promise.all([api.get<Option[]>(`/areas/townships/${id}/villages`),api.get('/statistics/townships'),api.get('/statistics/villages',{params:{township_id:id}})]).then(([v,t,s])=>{setVillages(v.data);setTownshipStat((t.data.items||[]).find((x:any)=>x.id===id)||null);setVillageStats(Object.fromEntries((s.data.items||[]).map((x:any)=>[x.id,x]))) }).catch(()=>{setVillages([]);setTownshipStat(null);setVillageStats({})}).finally(()=>setLoadingVillages(false))})}}).addTo(map)
      map.fitBounds(layer.getBounds(),{padding:[18,18]})
    }).catch(()=>setMessage('地图服务暂不可用。当前不会使用未经核实的边界。'))
    const resize=()=>map.invalidateSize();window.addEventListener('resize',resize)
    return ()=>{window.removeEventListener('resize',resize);map.remove()}
  },[])
  return <><div className="map-shell"><div ref={host} className="leaflet-map"/><div className="map-overlay"><span className={empty?'map-status-dot pending':'map-status-dot'}/>{message}</div></div><p className="map-caption">底图 © OpenStreetMap · 行政边界仅使用经核验的 WGS84 GeoJSON；没有可靠村界时不绘制村级范围。</p>{selected&&<section className="map-village-panel"><div><strong>{selected.name}</strong><span>乡镇平均价：{townshipStat?.reference_price_fen!=null?`¥${(townshipStat.reference_price_fen/100).toFixed(2)}/斤`:"暂无平均价"} · {townshipStat?.effective_quote_count??0} 条有效样本</span><button onClick={()=>{setSelected(null);setVillages([]);setTownshipStat(null);setVillageStats({})}}>收起</button></div>{!loadingVillages&&<ul>{villages.map(v=>{const s=villageStats[v.id];return <li key={v.id}>{v.name}<small>{s?.reference_price_fen!=null?`¥${(s.reference_price_fen/100).toFixed(2)}/斤 · ${s.effective_quote_count} 条样本`:s?`报价不足（${s.effective_quote_count} 条有效样本）`:'暂无报价'}</small></li>})}</ul>}</section>}</>
}

export function MarketMapDashboard(){
  const [towns,setTowns]=useState<Array<Option&{type?:string;planting_area_mu?:number|null}>>([])
  const [stats,setStats]=useState<any[]>([])
  const [selected,setSelected]=useState<string>('')
  const [metric,setMetric]=useState<'price'|'area'>('price')
  const [hasGeometry,setHasGeometry]=useState(false)
  const [geoFeatures,setGeoFeatures]=useState<TownFeature[]>([])
  const [error,setError]=useState('')
  useEffect(()=>{
    Promise.all([api.get('/areas/counties'),api.get('/statistics/townships'),api.get('/areas/geojson?level=townships')]).then(([county,stat,geo])=>{
      setStats(stat.data.items||[]);setGeoFeatures(geo.data.features||[]);setHasGeometry((geo.data.features||[]).length>0)
      const first=county.data[0]
      if(first)return api.get('/areas/townships',{params:{county_id:first.id}}).then(r=>setTowns(r.data))
      setTowns([])
    }).catch(()=>setError('行情服务暂不可用，当前不展示模拟行情。'))
  },[])

  const selectedTown=towns.find(t=>t.id===selected)
  const selectedStat=stats.find(x=>x.id===selected)
  const priceOf=(id:string)=>{
    const stat=stats.find(x=>x.id===id)
    return stat?.reference_price_fen!=null?`¥${(stat.reference_price_fen/100).toFixed(2)}`:'—'
  }
  const areaOf=(id:string):number|null|undefined=>{
    const stat=stats.find(x=>x.id===id)
    return stat?.planting_area_mu??towns.find(t=>t.id===id)?.planting_area_mu
  }
  const fmtArea=(mu:number|null|undefined)=>mu==null?'待录入':`${(mu/10000).toFixed(2)}万亩`
  const pinLabel=(id:string)=>metric==='price'?priceOf(id):fmtArea(areaOf(id))
  const rings=geoFeatures.flatMap(f=>shapeRings(f.geometry))
  const pts=rings.flat(1).filter((p:any)=>Array.isArray(p)&&Number.isFinite(p[0])&&Number.isFinite(p[1])) as number[][]
  const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1])
  const bounds:Bounds|null=pts.length?{minX:Math.min(...xs),maxX:Math.max(...xs),minY:Math.min(...ys),maxY:Math.max(...ys)}:null
  const aspectFix=bounds?Math.cos(((bounds.minY+bounds.maxY)/2)*Math.PI/180):1
  const spanX=bounds?(bounds.maxX-bounds.minX)*aspectFix:1, spanY=bounds?bounds.maxY-bounds.minY:1
  const unitScale=92/Math.max(spanX,spanY)
  const drawW=spanX*unitScale, drawH=spanY*unitScale
  const pad=3
  const viewBoxW=drawW+pad*2, viewBoxH=drawH+pad*2
  const project=(lon:number,lat:number,b:Bounds)=>[pad+((lon-b.minX)*aspectFix)*unitScale, pad+(b.maxY-lat)*unitScale]
  const polygonPath=(parts:number[][][],b:Bounds)=>parts.map(r=>r.map((p:number[],i:number)=>{const [x,y]=project(p[0],p[1],b);return `${i?'L':'M'} ${x} ${y}`}).join(' ')+' Z').join(' ')

  // Price labels are pinned on each township and nudged apart so neighbours stay readable.
  const pins=(()=>{
    if(!bounds) return [] as Array<{id:string;name:string;label:string;x:number;y:number;w:number;h:number}>
    const placed:Array<{x:number;y:number;w:number;h:number}>=[];const out=[]
    const ordered=[...geoFeatures].sort((a,b)=>{
      const pa=stats.find(x=>x.id===a.id)?.reference_price_fen??-1, pb=stats.find(x=>x.id===b.id)?.reference_price_fen??-1
      return pb-pa
    })
    for(const f of ordered){
      const centre=ringCentre(f.geometry); if(!centre) continue
      const label=pinLabel(f.id), name=f.properties.name
      // Approximate glyph width so the pill always contains its text.
      const labelWidth=[...label].reduce((sum,ch)=>sum+(/[\u4e00-\u9fa5]/.test(ch)?2.0:1.08),0)
      const w=Math.max([...name].length*1.55,labelWidth)+1.6, h=3.8
      const [baseX,baseY]=project(centre[0],centre[1],bounds)
      const offsets=[[0,0],[0,-2.5],[0,2.5],[-3.2,0],[3.2,0],[0,-5],[0,5],[-6,0],[6,0],[-4.6,-2.5],[4.6,2.5],[-4.6,2.5],[4.6,-2.5],[0,-7.5],[0,7.5],[-8,0],[8,0],[0,-10],[0,10],[-6,-5],[-6,5],[6,-5],[6,5],[0,-12.5],[0,12.5],[-10,0],[10,0]]
      let x=baseX,y=baseY
      for(const [dx,dy] of offsets){
        const cx=baseX+dx, cy=baseY+dy
        const clash=placed.some(p=>Math.abs(p.x-cx)<(p.w+w)/2+0.55&&Math.abs(p.y-cy)<(p.h+h)/2+0.45)
        if(!clash){x=cx;y=cy;break}
      }
      placed.push({x,y,w,h})
      out.push({id:f.id,name,label,x,y,w,h})
    }
    return out
  })()

  return <main className="market-map-dashboard mm-full">
    <div className="mm-top"><div><span className="mm-kicker"><i/> JINGNING APPLE · GEOGRAPHIC MARKET</span><h1>静宁苹果 <b>行情地图</b></h1><p>24 个乡镇的<strong>平均价</strong>与苹果园面积，直接标注在行政边界上</p></div><div className="mm-date">MARKET MAP <span>{new Date().toLocaleDateString('zh-CN')}</span></div></div>
    {error&&<div className="mm-alert">{error}</div>}
    <div className="mm-stage">
      {bounds?<svg className="mm-township-shapes mm-full-shapes" viewBox={`0 0 ${viewBoxW.toFixed(2)} ${viewBoxH.toFixed(2)}`} preserveAspectRatio="xMidYMid meet" role="img" aria-label="静宁县乡镇行政边界、平均价与苹果园面积">
        {geoFeatures.map(f=><path key={f.id} d={polygonPath(shapeRings(f.geometry),bounds)} className={selected===f.id?'selected':''} onClick={()=>setSelected(f.id)}><title>{f.properties.name}</title></path>)}
        {pins.map(p=><g key={p.id} className={`mm-pin${selected===p.id?' selected':''}`} role="button" aria-label={`${p.name} ${p.label}`} onClick={()=>setSelected(p.id)}>
          <rect x={p.x-p.w/2} y={p.y-p.h/2} width={p.w} height={p.h} rx={p.h/2}/>
          <text className="mm-pin-name" x={p.x} y={p.y-0.45} textAnchor="middle">{p.name}</text>
          <text className="mm-pin-price" x={p.x} y={p.y+1.85} textAnchor="middle">{p.label}</text>
        </g>)}
      </svg>:<div className="mm-map-empty"><MapPin size={30}/><b>地图边界待补充</b><small>当前暂无经核验的行政区几何</small></div>}
      <div className="mm-stage-switch" role="group" aria-label="地图指标">
        <button className={metric==='price'?'on':''} onClick={()=>setMetric('price')}>平均价</button>
        <button className={metric==='area'?'on':''} onClick={()=>setMetric('area')}>种植面积</button>
      </div>
      <div className="mm-stage-legend">{metric==='price'?<><span><i className="legend-green"/>乡镇平均价</span><span><i className="legend-muted"/>暂无报价</span><span className="mm-stage-note">标签金额 = 该镇审核报价平均价（元/斤）</span></>:<><span><i className="legend-green"/>苹果园面积</span><span className="mm-stage-note">单位：万亩</span></>}<span className="mm-stage-note">WGS84 · EPSG:4326 · {hasGeometry?'已加载核验边界':'暂无核验边界'}</span></div>
      {selectedTown?<section className="mm-stage-card"><header><small>SELECTED TOWNSHIP</small><b>{selectedTown.name}</b><button onClick={()=>setSelected('')} aria-label="收起">×</button></header><div className="mm-selected-price">{selectedStat?.reference_price_fen!=null?`¥${(selectedStat.reference_price_fen/100).toFixed(2)}`:'暂无平均价'}<small>{selectedStat?.reference_price_fen!=null?'/ 斤 · 平均价':'样本不足或暂无报价'}</small></div><div className="mm-selected-area"><span>苹果种植面积<small>2018年末 · 静宁统计年鉴—2019</small></span><b>{fmtArea(areaOf(selected))}{areaOf(selected)!=null&&<i>{areaOf(selected)!.toLocaleString('zh-CN')} 亩</i>}</b></div><div className="mm-selected-stats"><span><b>{selectedStat?.effective_quote_count??0}</b>有效样本</span><span><b>{selectedStat?.quote_count??0}</b>原始报价</span></div><p>价格为该镇审核后报价的平均价，少于 3 个有效样本不生成；面积取统计年鉴“苹果园面积”。</p></section>
        :<div className="mm-stage-hint">点击边界或标签查看乡镇行情与种植面积</div>}
    </div>
    <footer className="mm-bottom"><span><i/> 行情数据来自平台审核后的报价，按乡镇取平均价</span><span>{hasGeometry?'边界来源已核验 · WGS84':'行政区边界数据未配置'}</span></footer>
  </main>
}
