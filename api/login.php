<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';

[$db, $method, $body, $config] = startRequest(['POST', 'DELETE']);
$old = tokenHash($config);
$options = ['path'=>'/', 'secure'=>true, 'httponly'=>true, 'samesite'=>'Strict'];
if ($method === 'DELETE' || ($body['action'] ?? '') === 'logout') {
    if ($old) {
        run($db, 'DELETE FROM itj_admin_sessions WHERE token_hash=?', [$old]);
    }
    setcookie(SESSION_COOKIE, '', $options + ['expires'=>1]);
    respond(['ok'=>true]);
}
$email = strtolower(stringField($body, 'email', 254));
$password = $body['password'] ?? null;
if (!is_string($password) || strlen($password)>256 || $password==='' || str_contains($password, "\0")) {
    fail(400, 'Confira os campos de acesso.');
}
$client = hash_hmac('sha256', 'login:' . ($_SERVER['REMOTE_ADDR'] ?? ''), $config['key']);
run($db, "INSERT INTO itj_login_limits(client_hash) VALUES(?)
          ON DUPLICATE KEY UPDATE
          attempts=IF(window_start<=UTC_TIMESTAMP()-INTERVAL 15 MINUTE,1,attempts+1),
          window_start=IF(window_start<=UTC_TIMESTAMP()-INTERVAL 15 MINUTE,UTC_TIMESTAMP(),window_start)", [$client]);
if ((int)one($db, 'SELECT attempts FROM itj_login_limits WHERE client_hash=?', [$client])['attempts'] > 10) {
    header('Retry-After: 900');
    fail(429, 'Muitas tentativas. Aguarde 15 minutos.');
}
if (strlen($password) > 72 || !password_verify($password, $config['admin_hash']) || !hash_equals($config['admin_email'], $email)) {
    fail(401, 'E-mail ou senha incorretos.');
}
$token = bin2hex(random_bytes(32));
insideTransaction($db, function () use ($db, $client, $old, $token, $config) {
    run($db, 'DELETE FROM itj_admin_sessions WHERE token_hash=? OR expires_at<=UTC_TIMESTAMP()', [$old]);
    run($db, 'DELETE FROM itj_login_limits WHERE client_hash=? OR window_start<UTC_TIMESTAMP()-INTERVAL 1 DAY', [$client]);
    run($db, 'INSERT INTO itj_admin_sessions(token_hash,expires_at) VALUES(?,UTC_TIMESTAMP()+INTERVAL 8 HOUR)',
        [hash_hmac('sha256', $token, $config['key'])]);
});
setcookie(SESSION_COOKIE, $token, $options + ['expires'=>time()+28800]);
respond(['ok'=>true]);
