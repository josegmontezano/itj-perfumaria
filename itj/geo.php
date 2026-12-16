<?php
declare(strict_types=1);
defined('ITJ_APP') || exit;

const GEO_DATABASE = __DIR__ . '/city.mmdb';

function readGeoDatabase(string $path): MaxMind\Db\Reader
{
    require_once __DIR__ . '/maxmind/autoload.php';
    $reader = new MaxMind\Db\Reader($path);
    if (stripos($reader->metadata()->databaseType, 'City') === false) {
        $reader->close();
        throw new RuntimeException('Base de cidades incompatível.');
    }
    return $reader;
}
function geoReady(): bool
{
    if (!is_readable(GEO_DATABASE)) {
        return false;
    }
    try {
        readGeoDatabase(GEO_DATABASE)->close();
        return true;
    } catch (Throwable) {
        return false;
    }
}

function locationFor(string $ip): array
{
    $empty = ['', '', ''];
    if (!is_readable(GEO_DATABASE) ||
        !filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE)) {
        return $empty;
    }
    try {
        $reader = readGeoDatabase(GEO_DATABASE);
        $record = $reader->get($ip);
        $reader->close();
        $country = $record['country']['iso_code'] ?? '';
        $sub = $record['subdivisions'][0] ?? [];
        $state = $sub['iso_code'] ?? $sub['names']['pt-BR'] ?? $sub['names']['en'] ?? '';
        $city = $record['city']['names']['pt-BR'] ?? $record['city']['names']['en'] ?? '';
        return [substr($country,0,2), mb_substr($state,0,100), mb_substr($city,0,120)];
    } catch (Throwable) {
        return $empty;
    }
}
