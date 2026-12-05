<?php
declare(strict_types=1);
// A separate test database only; never runs against configured production DSNs.
$root = dirname(__DIR__);
$testFile = $root.'/storage/import-test-'.bin2hex(random_bytes(6)).'.sqlite';
putenv('PORTAL_DSN=sqlite:'.$testFile);
require $root.'/src/bootstrap.php';
$php = escapeshellarg(PHP_BINARY);
$ext = escapeshellarg('extension_dir='.ini_get('extension_dir'));
$command = "$php -n -d $ext -d extension=pdo_sqlite ".escapeshellarg($root.'/scripts/import.php');
function runImport(string $command, string $input, int $expected): void {
    exec($command.' '.escapeshellarg($input).' 2>&1', $lines, $status);
    if ($status !== $expected) throw new RuntimeException(implode("\n",$lines));
}
function check(bool $condition, string $label): void {
    if (!$condition) throw new RuntimeException($label);
    echo 'PASS '.$label.PHP_EOL;
}
runImport($command, $root.'/data/facilities.csv', 0);
runImport($command, $root.'/data/facilities.csv', 0);
check((int)query('SELECT COUNT(*) FROM facilities')->fetchColumn() === 170, 'reimport is idempotent');
$first = query('SELECT * FROM facilities ORDER BY `facilityId` LIMIT 1')->fetch();
$input = $root.'/storage/test-input-'.bin2hex(random_bytes(6)).'.csv';
function writeRows(string $path, array $rows): void {
    $f = fopen($path,'wb'); fputcsv($f,FIELDS,',','"','');
    foreach ($rows as $r) fputcsv($f,array_values($r),',','"','');
    fclose($f);
}
$first['isPublished'] = 'false';
writeRows($input,[$first]); runImport($command,$input,0);
check((int)query('SELECT COUNT(*) FROM facilities')->fetchColumn() === 170, 'absent records are retained');
check(search(['q'=>''])['total'] === 169, 'unpublished record is excluded from search');
check(!query("SELECT * FROM facilities WHERE `slug` = ? AND `isPublished` = 'true'",[$first['slug']])->fetch(), 'unpublished detail is excluded');
$first['isPublished'] = 'TRUE'; writeRows($input,[$first]); runImport($command,$input,1);
check(search(['q'=>''])['total'] === 169, 'invalid publication input rejected without changes');
$first['isPublished'] = 'true'; $first['slug'] .= '-changed';
writeRows($input,[$first]); runImport($command,$input,1);
check(search(['q'=>''])['total'] === 169, 'stable URL change rejected and transaction rolled back');
check(!safeWebsite('javascript:alert(1)') && safeWebsite('https://example.com'), 'external link scheme validation');
echo 'All import checks passed; isolated test artifacts retained.'.PHP_EOL;
