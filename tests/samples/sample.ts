// TODO: split this module
import { x } from "./x";
export interface Props { name: string; }
export type Id = string | number;
export enum Color { Red, Green }
export class Player extends Base {
  private hp = 100;
  constructor(public name: string) { super(); }
  async takeDamage(amount: number): Promise<void> {
    if (amount > 0) { this.hp -= amount; }
    const msg = "function fake() {";
  }
  get alive(): boolean { return this.hp > 0; }
}
export function spawn(n: number) {
  for (let i = 0; i < n; i++) { create(i); }
  return n;
}
export const heal = async (p: Player, v: number): Promise<number> => {
  return v;
};
const onClick = (e) => e.preventDefault();
