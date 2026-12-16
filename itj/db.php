<?php
declare(strict_types=1);
defined('ITJ_APP') || exit;

function httpsRequest(): bool
{
    return (!empty($_SERVER['HTTPS']) && strtolower($_SERVER['HTTPS']) !== 'off')
        || (int)($_SERVER['SERVER_PORT'] ?? 0) === 443
        || (getenv('ITJ_HTTPS_PROXY') === '1' && ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https');
}

function sameHost(): bool
{
    $origin = strtolower($_SERVER['HTTP_ORIGIN'] ?? '');
    $host = strtolower($_SERVER['HTTP_HOST'] ?? '');
    return $host !== '' && $origin === 'https://' . $host
        && ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? 'same-origin') === 'same-origin';
}

function connectStore(array $config): PDO
{
    $dsn = sprintf('mysql:host=%s;port=%d;dbname=%s;charset=utf8mb4',
        $config['host'], $config['port'], $config['database']);
    $db = new PDO($dsn, $config['user'], $config['password'], [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_STRINGIFY_FETCHES => false,
        PDO::ATTR_EMULATE_PREPARES => false,
        PDO::ATTR_TIMEOUT => 7,
        PDO::MYSQL_ATTR_MULTI_STATEMENTS => false,
    ]);
    $db->exec("SET time_zone = '+00:00'");
    return $db;
}

function run(PDO $db, string $sql, array $params = []): PDOStatement
{
    $statement = $db->prepare($sql);
    $statement->execute($params);
    return $statement;
}

function many(PDO $db, string $sql, array $params = []): array
{
    return run($db, $sql, $params)->fetchAll();
}

function one(PDO $db, string $sql, array $params = []): ?array
{
    return run($db, $sql, $params)->fetch() ?: null;
}

function insideTransaction(PDO $db, callable $action): mixed
{
    $db->beginTransaction();
    try {
        $result = $action();
        $db->commit();
        return $result;
    } catch (Throwable $error) {
        if ($db->inTransaction()) {
            $db->rollBack();
        }
        throw $error;
    }
}
