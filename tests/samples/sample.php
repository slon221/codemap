<?php
class Cart {
    public function add($item) {
        $this->items[] = $item;
    }
    private static function total(): int { return 0; }
}
function helper($a) { return $a; }
