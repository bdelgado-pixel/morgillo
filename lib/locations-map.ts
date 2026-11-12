import type { Branch } from "../types/content";

export type MapCamera = {x:number;y:number;zoom:number};
export const overviewCamera: MapCamera = {x:325,y:350,zoom:1};
export function projectLocation([lon,lat]:[number,number]):[number,number] {return [(lon+83)*35,(2-lat)*35];}
export function focusMap(coordinates:[number,number],zoom:number):MapCamera {
  const [x,y]=projectLocation(coordinates),z=Math.min(3.5,Math.max(1,zoom));
  return {x:Math.max(325/z,Math.min(650-325/z,x)),y:Math.max(-80+430/z,Math.min(780-430/z,y)),zoom:z};
}
export function screenPoint(coordinates:[number,number],camera:MapCamera):[number,number] {
  const [x,y]=projectLocation(coordinates);
  return [325+(x-camera.x)*camera.zoom,350+(y-camera.y)*camera.zoom];
}
export type LocationNode = {id:string;branches:Branch[];coordinates:[number,number]};
export function mapLocationNodes(branches:Branch[],zoom:number):LocationNode[] {
  // Group nearby city points by distance, including locations added in Django.
  const remaining=branches.filter((branch):branch is Branch & {coordinates:[number,number]}=>branch.coordinates!==null);
  const nodes:LocationNode[]=[];
  while(remaining.length) {
    const members=[remaining.shift()!];
    for(let i=0;i<members.length;i++) {
      const [x,y]=projectLocation(members[i].coordinates);
      for(let j=remaining.length-1;j>=0;j--) {
        const [otherX,otherY]=projectLocation(remaining[j].coordinates);
        if(Math.hypot(x-otherX,y-otherY)*zoom<48) members.push(...remaining.splice(j,1));
      }
    }
    nodes.push({id:members.map(branch=>branch.id).sort().join('-'),branches:members,coordinates:[members.reduce((sum,b)=>sum+b.coordinates[0],0)/members.length,members.reduce((sum,b)=>sum+b.coordinates[1],0)/members.length]});
  }
  return nodes;
}
