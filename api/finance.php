<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';

[$db, $method, $b] = startRequest(['GET', 'POST'], true);
if ($method === 'GET') {
    $month = $_GET['month'] ?? '';
    if (!is_string($month) || !preg_match('/^20\d\d-(0[1-9]|1[0-2])$/D', $month)) {
        fail(400, 'Competência inválida.');
    }
    $start = $month . '-01';
    $dates = [$start, (new DateTimeImmutable($start))->modify('+1 month')->format('Y-m-d')];
    $entries = many($db, 'SELECT id,direction,description,category,amount_cents,entry_date,status,payment_method,notes,version
        FROM itj_financial_entries WHERE entry_date>=? AND entry_date<? ORDER BY entry_date DESC,id DESC', $dates);
    $history = many($db, "SELECT h.action,h.before_data,h.after_data,DATE_FORMAT(h.changed_at,'%Y-%m-%dT%H:%i:%sZ') changed_at
        FROM itj_financial_history h JOIN itj_financial_entries e ON e.id=h.entry_id
        WHERE e.entry_date>=? AND e.entry_date<? ORDER BY h.id DESC LIMIT 50", $dates);
    foreach ($history as &$line) {
        foreach (['before_data','after_data'] as $field) {
            if ($line[$field] !== null) {
                $line[$field] = json_decode($line[$field], true, 32, JSON_THROW_ON_ERROR);
            }
        }
    }
    unset($line);
    respond(compact('entries', 'history'));
}
$values = [
    optionField($b, 'direction', ['income','expense']),
    stringField($b, 'description', 180), stringField($b, 'category', 100),
    numberField($b, 'amount_cents', 1, 100000000), dateField($b['entry_date'] ?? null),
    optionField($b, 'status', ['paid','pending','cancelled']),
    optionField($b, 'payment_method', ['cash','pix','card','transfer','other','unknown']),
    stringField($b, 'notes', 2000, false),
];

$entry = insideTransaction($db, static function () use ($db, $values, $b) {
    $before = null;
    if (isset($b['id'])) {
        $id = numberField($b, 'id');
        $version = numberField($b, 'version');
        $before = one($db, 'SELECT * FROM itj_financial_entries WHERE id=? FOR UPDATE', [$id]);
        if (!$before || (int)$before['version'] !== $version) {
            fail(409, 'Este lançamento foi alterado. Atualize a página antes de salvar.');
        }
        run($db, 'UPDATE itj_financial_entries SET direction=?,description=?,category=?,amount_cents=?,
            entry_date=?,status=?,payment_method=?,notes=?,version=version+1,updated_at=UTC_TIMESTAMP(3)
            WHERE id=? AND version=?', [...$values, $id, $version]);
    } else {
        run($db, 'INSERT INTO itj_financial_entries
            (direction,description,category,amount_cents,entry_date,status,payment_method,notes)
            VALUES(?,?,?,?,?,?,?,?)', $values);
        $id = (int)$db->lastInsertId();
    }
    $after = one($db, 'SELECT * FROM itj_financial_entries WHERE id=?', [$id]);
    run($db, 'INSERT INTO itj_financial_history(entry_id,action,before_data,after_data) VALUES(?,?,?,?)',
        [$id, $before ? 'update' : 'insert', $before ? json_encode($before, JSON_THROW_ON_ERROR) : null,
         json_encode($after, JSON_THROW_ON_ERROR)]);
    return ['id'=>$id, 'version'=>$after['version']];
});
respond(['ok'=>true, 'entry'=>$entry]);
