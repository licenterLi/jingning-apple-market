import axios from 'axios'
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api/v1', timeout: 8000 })
api.interceptors.request.use(config => { const token=localStorage.getItem('jam_access_token'); if(token) config.headers.Authorization=`Bearer ${token}`; return config })
export interface Overview { today_quote_count:number; townships_with_prices:number; villages_with_prices:number; county_reference_price_fen:number|null }
export async function getOverview(params?:Record<string,string>){ const {data}=await api.get<Overview>('/statistics/overview',{params}); return data }
export type Option={id:string;name:string}
export type Discussion={id:string;title:string;body:string;author:string;author_username?:string|null;township_id:string|null;township_name:string|null;variety_id:string|null;variety_name:string|null;reply_count:number;created_at:string;last_active_at:string;status:string;replies?:DiscussionReply[]}
export type DiscussionReply={id:string;author:string;body:string;created_at:string}
export type Quote={id:string;township_id:string;township_name:string|null;village_id:string|null;village_name:string|null;transaction_type_id:string;transaction_type_name?:string|null;variety_id:string;variety_name?:string|null;grade_id:string;grade_name?:string|null;price_fen:number;quote_date:string;audit_status:string;description:string|null}
export async function getOptions(){return (await api.get<{transaction_types:Option[];varieties:Option[];grades:Option[]}>('/options')).data}
export async function getTownships(countyId:string){return (await api.get<Option[]>('/areas/townships',{params:{county_id:countyId}})).data}
export async function getVillages(townshipId:string){return (await api.get<Option[]>('/areas/villages',{params:{township_id:townshipId}})).data}
export async function getCounties(){return (await api.get<Array<Option & {code:string}>>('/areas/counties')).data}
