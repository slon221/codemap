pub struct Player<'a> { name: &'a str }
pub enum Kind { A, B }
pub trait Hit { fn hit(&mut self, d: f32); }
impl<'a> Player<'a> {
    pub fn new(name: &'a str) -> Self {
        Player { name }
    }
    fn private_thing(&self) -> u32 { 1 }
}
impl Hit for Player<'_> {
    fn hit(&mut self, d: f32) {
        let s = "fn fake() {";
    }
}
pub async fn main_loop() {}
