<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';
require dirname(__DIR__) . '/itj/geo.php';

function eventUuid(mixed $value): string
{
    if (!is_string($value) || !preg_match('/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/iD', $value)) {
        fail(400, 'Identificador inválido.');
    }
    return strtolower($value);
}

[$db, $method, $b, $config] = startRequest(['POST','DELETE']);
$visitor = hash_hmac('sha256', 'v:' . eventUuid($b['visitor'] ?? null), $config['key']);
if ($method === 'DELETE' || ($b['action'] ?? '') === 'revoke') {
    run($db, 'DELETE FROM itj_traffic WHERE visitor_hash=?', [$visitor]);
    respond(null, 204);
}
if (($b['consent'] ?? null) !== true) {
    fail(400, 'Autorização necessária.');
}
$event = eventUuid($b['event'] ?? null);
$session = hash_hmac('sha256', 's:' . eventUuid($b['session'] ?? null), $config['key']);
$agent = $_SERVER['HTTP_USER_AGENT'] ?? '';
if ($agent === '' || preg_match('/bot|crawler|spider|headless|preview|curl|python-requests/i', $agent)) {
    respond(null, 204);
}
$now = new DateTimeImmutable();
$since = $now->modify('-1 minute')->format('Y-m-d H:i:s.v');
$recent = one($db, 'SELECT COUNT(*) n FROM itj_traffic WHERE visitor_hash=? AND visited_at>=?', [$visitor,$since]);
if ((int)$recent['n'] >= 15) {
    respond(null, 204);
}
$device = preg_match('/ipad|tablet|android(?!.*mobile)/i', $agent) ? 'tablet' :
    (preg_match('/mobile|iphone|android/i', $agent) ? 'mobile' : 'desktop');
[$country, $region, $city] = locationFor($_SERVER['REMOTE_ADDR'] ?? '');
run($db, 'INSERT INTO itj_traffic(event_id,visitor_hash,session_hash,visited_at,country,region,city,device)
    VALUES(?,?,?,?,?,?,?,?) ON DUPLICATE KEY UPDATE event_id=event_id',
    [$event, $visitor, $session, $now->format('Y-m-d H:i:s.v'), $country, $region, $city, $device]);
run($db, 'DELETE FROM itj_traffic WHERE visited_at < DATE_SUB(?,INTERVAL 25 MONTH) LIMIT 500',
    [$now->format('Y-m-d H:i:s')]);
respond(null, 204);
