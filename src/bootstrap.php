<?php
declare(strict_types=1);

const FIELDS = ['facilityId','officeNumber','companyId','companyName','name','slug','prefecture','city','ward','area','type','icon','color','desc','tags','address','tel','hours','website','serviceArea','isPublished','contactStatus','updatedAt','createdAt'];

function db(): PDO {
    static $pdo;
    if ($pdo) return $pdo;
    $root = dirname(__DIR__);
    $config = is_file($root.'/config.local.php') ? require $root.'/config.local.php' : [];
    $dsn = getenv('PORTAL_DSN') ?: ($config['dsn'] ?? 'sqlite:'.$root.'/storage/portal.sqlite');
    $pdo = new PDO($dsn, getenv('PORTAL_DB_USER') ?: ($config['user'] ?? null), getenv('PORTAL_DB_PASSWORD') ?: ($config['password'] ?? null), [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES => false,
    ]);
    return $pdo;
}

function e(?string $value): string { return htmlspecialchars($value ?? '', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
function param(string $key): string {
    $value = $_GET[$key] ?? '';
    if (!is_string($value) || strlen($value) > 600 || !preg_match('//u', $value)) {
        http_response_code(400);
        exit('検索条件が正しくありません。');
    }
    return trim($value);
}
function url(array $params = []): string {
    $query = http_build_query(array_filter($params, fn($v) => $v !== '' && $v !== null));
    return '/facilities'.($query ? '?'.$query : '');
}
function detailUrl(array $f): string { return '/facilities/'.rawurlencode($f['slug']); }
function safeWebsite(string $url): bool { return (bool) filter_var($url, FILTER_VALIDATE_URL) && in_array(strtolower(parse_url($url, PHP_URL_SCHEME) ?? ''), ['https','http'], true); }
function query(string $sql, array $values = []): PDOStatement {
    $stmt = db()->prepare($sql);
    $stmt->execute($values);
    return $stmt;
}

function search(array $filters): array {
    $where = ["`isPublished` = 'true'"];
    $values = [];
    foreach (['area','type','city','ward'] as $field) {
        if (($filters[$field] ?? '') !== '') { $where[] = "`$field` = ?"; $values[] = $filters[$field]; }
    }
    $words = preg_split('/[\s\x{3000}]+/u', $filters['q'] ?? '', -1, PREG_SPLIT_NO_EMPTY);
    foreach ($words as $word) {
        $like = '%'.strtr($word, ['!'=>'!!','%'=>'!%','_'=>'!_']).'%';
        $where[] = "(`name` LIKE ? ESCAPE '!' OR `address` LIKE ? ESCAPE '!' OR `type` LIKE ? ESCAPE '!' OR `companyName` LIKE ? ESCAPE '!')";
        array_push($values, $like, $like, $like, $like);
    }
    $clause = implode(' AND ', $where);
    $total = (int) query('SELECT COUNT(*) FROM facilities WHERE '.$clause, $values)->fetchColumn();
    $pages = max(1, (int) ceil($total / 12));
    $page = max(1, min($pages, (int)($filters['page'] ?? 1)));
    $offset = ($page - 1) * 12;
    $rows = query('SELECT * FROM facilities WHERE '.$clause.' ORDER BY `facilityId` LIMIT 12 OFFSET '.$offset, $values)->fetchAll();
    return compact('total','pages','page','rows');
}
