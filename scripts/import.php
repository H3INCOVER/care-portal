<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
require dirname(__DIR__).'/src/bootstrap.php';

// Validate the whole input before touching the database. Updates are by stable ID;
// rows absent from a later CSV are intentionally retained, never auto-deleted.
try {
    $path = $argv[1] ?? dirname(__DIR__).'/data/facilities.csv';
    $handle = fopen($path, 'rb');
    if (!$handle) throw new RuntimeException('CSV could not be opened');
    $headers = fgetcsv($handle, 0, ',', '"', '');
    if ($headers !== FIELDS) throw new RuntimeException('Unexpected CSV columns or order');
    $rows = []; $ids = []; $slugs = [];
    while (($row = fgetcsv($handle, 0, ',', '"', '')) !== false) {
        if (count($row) !== count(FIELDS)) throw new RuntimeException('Invalid CSV row width');
        foreach ($row as $value) if (!preg_match('//u', $value)) throw new RuntimeException('Invalid UTF-8');
        $r = array_combine(FIELDS, $row);
        if (!preg_match('/^f[0-9]+$/D', $r['facilityId']) || !preg_match('/^[a-zA-Z0-9_-]+$/D', $r['slug'])) throw new RuntimeException('Invalid ID or slug');
        if (!in_array($r['isPublished'], ['true','false'], true)) throw new RuntimeException('Invalid publication state');
        if (isset($ids[$r['facilityId']]) || isset($slugs[$r['slug']])) throw new RuntimeException('Duplicate ID or slug');
        foreach (['name','type','prefecture','city','area','address'] as $field) if ($r['isPublished'] === 'true' && trim($r[$field]) === '') throw new RuntimeException('Missing published field: '.$field);
        $ids[$r['facilityId']] = true; $slugs[$r['slug']] = true; $rows[] = $r;
    }
    fclose($handle);
    if (!$rows) throw new RuntimeException('Empty input');
    $pdo = db();
    $mysql = $pdo->getAttribute(PDO::ATTR_DRIVER_NAME) === 'mysql';
    $columns = array_map(fn($f) => '`'.$f.'` '.match ($f) {
        'facilityId' => 'VARCHAR(64) PRIMARY KEY',
        'slug' => 'VARCHAR(191) NOT NULL UNIQUE',
        default => 'TEXT NOT NULL',
    }, FIELDS);
    $pdo->exec('CREATE TABLE IF NOT EXISTS facilities ('.implode(',', $columns).')'.($mysql ? ' ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin' : ''));
    $pdo->beginTransaction();
    $inserted = 0; $updated = 0;
    foreach ($rows as $r) {
        $exists = query('SELECT `slug` FROM facilities WHERE `facilityId` = ?', [$r['facilityId']])->fetchColumn();
        if ($exists !== false) {
            if ($exists !== $r['slug']) throw new RuntimeException('Existing URL change requires explicit migration: '.$r['facilityId']);
            $fields = array_values(array_filter(FIELDS, fn($f) => $f !== 'facilityId'));
            query('UPDATE facilities SET '.implode(',', array_map(fn($f) => '`'.$f.'` = ?', $fields)).' WHERE `facilityId` = ?', [...array_map(fn($f) => $r[$f], $fields), $r['facilityId']]);
            $updated++;
        } else {
            query('INSERT INTO facilities (`'.implode('`,`', FIELDS).'`) VALUES ('.implode(',', array_fill(0,count(FIELDS),'?')).')', array_values($r));
            $inserted++;
        }
    }
    $pdo->commit();
    echo json_encode(['inserted'=>$inserted,'updated'=>$updated,'total'=>(int)query('SELECT COUNT(*) FROM facilities')->fetchColumn()], JSON_UNESCAPED_UNICODE).PHP_EOL;
} catch (Throwable $error) {
    if (isset($pdo) && $pdo->inTransaction()) $pdo->rollBack();
    fwrite(STDERR, $error->getMessage().PHP_EOL);
    exit(1);
}
