<?php
declare(strict_types=1);
defined('ITJ_APP') || exit;

/** Início inclusivo e primeiro dia fora do período, na hora civil de Brasília. */
function periodDates(string $date, string $period): array
{
    $day = new DateTimeImmutable($date, new DateTimeZone('America/Sao_Paulo'));
    $month = $day->modify('first day of this month');
    $year = $month->setDate((int)$month->format('Y'), 1, 1);
    [$begin, $end] = match ($period) {
        'day' => [$day, $day->modify('+1 day')],
        'half' => (int)$day->format('j') <= 15
            ? [$month, $month->modify('+15 days')]
            : [$month->modify('+15 days'), $month->modify('+1 month')],
        'month' => [$month, $month->modify('+1 month')],
        'year' => [$year, $year->modify('+1 year')],
    };
    return [$begin->format('Y-m-d'), $end->format('Y-m-d')];
}
