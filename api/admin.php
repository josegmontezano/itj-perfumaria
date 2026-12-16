<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';

[$db, $method, $b] = startRequest(['GET', 'POST'], true);
if ($method === 'GET') {
    $products = many($db, 'SELECT id,name,brand,price_cents,discount,discount_scope,family,notes,stock,
        image_path,description,active,version FROM itj_products ORDER BY id');
    foreach ($products as &$row) {
        $row['active'] = (bool)$row['active'];
    }
    unset($row);
    $history = many($db, "SELECT DATE_FORMAT(m.changed_at,'%Y-%m-%dT%H:%i:%sZ') changed_at,
        m.previous_stock,m.new_stock,p.name FROM itj_stock_movements m
        JOIN itj_products p ON p.id=m.product_id ORDER BY m.id DESC LIMIT 100");
    respond(compact('products', 'history'));
}
$id = numberField($b, 'id');
$version = numberField($b, 'version');
if (!is_bool($b['active'] ?? null) || !array_key_exists('stock', $b)) {
    fail(400, 'Informe a visibilidade e o estoque.');
}
$stock = $b['stock'] === null ? null : numberField($b, 'stock', 0, 100000);
$values = [
    stringField($b, 'name', 140), stringField($b, 'brand', 100, false),
    numberField($b, 'price_cents', 1, 10000000), numberField($b, 'discount', 0, 100),
    optionField($b, 'discount_scope', ['cash_pix', 'cash']), stringField($b, 'family', 100),
    stringField($b, 'notes', 2000, false), $stock, stringField($b, 'description', 1000, false),
    (int)$b['active'], $id, $version,
];
insideTransaction($db, static function () use ($db, $values, $id, $version, $stock) {
    $row = one($db, 'SELECT stock,version FROM itj_products WHERE id=? FOR UPDATE', [$id]);
    if (!$row || (int)$row['version'] !== $version) {
        fail(409, 'O produto foi alterado. Atualize a página antes de salvar.');
    }
    run($db, 'UPDATE itj_products SET name=?,brand=?,price_cents=?,discount=?,discount_scope=?,
        family=?,notes=?,stock=?,description=?,active=?,version=version+1,updated_at=UTC_TIMESTAMP(3)
        WHERE id=? AND version=?', $values);
    if ($row['stock'] !== $stock) {
        run($db, 'INSERT INTO itj_stock_movements(product_id,previous_stock,new_stock) VALUES(?,?,?)',
            [$id,$row['stock'],$stock]);
    }
});
respond(['ok'=>true, 'product'=>['id'=>$id, 'version'=>$version+1]]);
