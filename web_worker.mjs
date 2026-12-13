import {calculate} from './web_planner.mjs';
self.onmessage=e=>{try{self.postMessage({ok:true,data:calculate(e.data)});}catch(error){self.postMessage({ok:false,error:String(error.message||error)});}};
