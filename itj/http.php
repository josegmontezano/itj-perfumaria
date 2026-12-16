<?php
declare(strict_types=1);
defined('ITJ_APP') || exit;
ini_set('display_errors', '0');
date_default_timezone_set('America/Sao_Paulo');
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, private');
header('X-Content-Type-Options: nosniff');
header('X-Robots-Tag: noindex');
require_once __DIR__ . '/db.php';

final class RequestFailure extends RuntimeException {}
function fail(int $status, string $message): never
{
    throw new RequestFailure($message, $status);
}

function respond(mixed $data = null, int $status = 200): never
{
    http_response_code($status);
    if ($status !== 204) {
        echo json_encode($data, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    }
    exit;
}

set_exception_handler(static function (Throwable $error): void {
    if ($error instanceof RequestFailure) {
        respond(['error' => $error->getMessage()], $error->getCode());
    }
    error_log('ITJ ' . get_class($error) . ' ' . $error->getCode() . ' em ' .
        basename($error->getFile()) . ' linha ' . $error->getLine());
    respond(['error' => 'Serviço temporariamente indisponível. Confira a configuração da loja.'], 503);
});

const SESSION_COOKIE = '__Host-itj_admin';
function tokenHash(array $config): ?string
{
    $v = $_COOKIE[SESSION_COOKIE] ?? '';
    if (!is_string($v) || !preg_match('/^[0-9a-f]{64}$/D', $v)) {
        return null;
    }
    return hash_hmac('sha256', $v, $config['key']);
}

function startRequest(array $methods, bool $admin = false): array
{
    $method = $_SERVER['REQUEST_METHOD'];
    if (!in_array($method, $methods, true)) {
        header('Allow: ' . implode(', ', $methods));
        fail(405, 'Método não permitido.');
    }
    if (!httpsRequest()) {
        fail(403, 'Use a versão HTTPS da loja.');
    }
    $body = [];
    if ($method !== 'GET') {
        if (!sameHost()) {
            fail(403, 'Origem não autorizada.');
        }
        $raw = file_get_contents('php://input', false, null, 0, 20481);
        if ($raw === false || strlen($raw) > 20480) {
            fail(413, 'Dados muito extensos.');
        }
        if ($raw !== '' || $method === 'POST') {
            if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') {
                fail(415, 'Use JSON.');
            }
            $body = json_decode($raw, true, 20);
            if (!is_array($body)) {
                fail(400, 'Dados inválidos.');
            }
        }
    }
    if (!is_file(__DIR__ . '/config.php')) {
        fail(503, 'A loja ainda não foi configurada.');
    }
    $config = require __DIR__ . '/config.php';
    $db = connectStore($config);
    if ($admin) {
        $token = tokenHash($config);
        if (!$token || !one($db, 'SELECT 1 FROM itj_admin_sessions WHERE token_hash=? AND expires_at>UTC_TIMESTAMP()', [$token])) {
            fail(401, 'Sessão inválida ou expirada.');
        }
    }
    return [$db, $method, $body, $config];
}

function numberField(array $data, string $field, int $min = 1, int $max = 2147483647): int
{
    $v = $data[$field] ?? null;
    if (!is_int($v) || $v < $min || $v > $max) {
        fail(400, 'Valor numérico inválido.');
    }
    return $v;
}
function stringField(array $data, string $field, int $max, bool $required = true): string
{
    $v = $data[$field] ?? null;
    if (!is_string($v) || ($required && trim($v) === '') || mb_strlen($v, 'UTF-8') > $max) {
        fail(400, 'Confira os campos de texto.');
    }
    return trim($v);
}
function optionField(array $data, string $field, array $allowed): string
{
    if (!in_array($data[$field] ?? null, $allowed, true)) {
        fail(400, 'Opção inválida.');
    }
    return $data[$field];
}
function dateField(mixed $value): string
{
    if (!is_string($value) || !preg_match('/^(20\d\d)-(\d\d)-(\d\d)$/D', $value, $m) ||
        !checkdate((int)$m[2], (int)$m[3], (int)$m[1])) {
        fail(400, 'Data inválida.');
    }
    return $value;
}
