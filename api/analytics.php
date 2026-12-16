<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';
require dirname(__DIR__) . '/itj/time.php';
require dirname(__DIR__) . '/itj/geo.php';

[$db] = startRequest(['GET'], true);
$today = date('Y-m-d');
$date = dateField($_GET['date'] ?? $today);
$period = optionField(['period'=>$_GET['period'] ?? 'month'], 'period', ['day','half','month','year']);
$dates = periodDates($date, $period);
[$start, $endExclusive] = $dates;
$where = ' FROM itj_traffic WHERE visited_at>=? AND visited_at<? ';
$counts = 'COUNT(DISTINCT visitor_hash) visitors, COUNT(*) views';
$totals = "SELECT $counts, COUNT(DISTINCT session_hash) sessions" . $where;
$quick = [];
$labels = ['day'=>'Hoje', 'half'=>'Quinzena atual', 'month'=>'Mês atual', 'year'=>'Ano atual'];
$pattern = match ($period) {
    'day' => '%H:00',
    'year' => '%Y-%m',
    default => '%Y-%m-%d',
};
run($db, 'DELETE FROM itj_traffic WHERE visited_at<DATE_SUB(?,INTERVAL 25 MONTH)', [date('Y-m-d H:i:s')]);
$db->beginTransaction();
$total = one($db, $totals, $dates);
foreach ($labels as $key=>$label) {
    $range = periodDates($today, $key);
    $quick[] = ['label'=>$label] + ($range === $dates ? $total : one($db, $totals, $range));
}
$trend = many($db, "SELECT DATE_FORMAT(visited_at,'$pattern') label, $counts $where GROUP BY 1 ORDER BY 1", $dates);
$hours = many($db, "SELECT HOUR(visited_at) AS `hour`, $counts $where GROUP BY 1 ORDER BY 1", $dates);
$week = many($db, "SELECT WEEKDAY(visited_at)+1 AS `day`, COUNT(*) views $where GROUP BY 1 ORDER BY 1", $dates);
$devices = many($db, "SELECT device label, COUNT(*) views $where GROUP BY 1 ORDER BY 2 DESC", $dates);
$geo = [];
foreach (['country', 'region', 'city'] as $kind) {
    $label = match ($kind) {
        'country' => "COALESCE(NULLIF(country,''),'Não informado')",
        'region' => "CONCAT_WS(' / ',COALESCE(NULLIF(region,''),'Não informado'),NULLIF(country,''))",
        'city' => "CONCAT_WS(' / ',COALESCE(NULLIF(city,''),'Não informado'),NULLIF(region,''),NULLIF(country,''))",
    };
    $rows = many($db, "SELECT $label label, $counts $where GROUP BY 1 ORDER BY visitors DESC, label", $dates);
    foreach ($rows as $row) {
        $geo[] = ['kind'=>$kind] + $row;
    }
}
$db->commit();
$geoReady = geoReady();
respond(compact('period','start','endExclusive','total','quick','trend','hours','week','devices','geo','geoReady'));
