<?php
declare(strict_types=1);
require dirname(__DIR__).'/src/bootstrap.php';
header('Content-Type: text/html; charset=UTF-8');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: strict-origin-when-cross-origin');
header("Content-Security-Policy: default-src 'self'; img-src 'self'; style-src 'self'; script-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
if (!in_array($_SERVER['REQUEST_METHOD'], ['GET','HEAD'], true)) { header('Allow: GET, HEAD'); http_response_code(405); exit('Method not allowed'); }
$path = rtrim(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH) ?: '/', '/') ?: '/';
$mode = $path === '/' ? 'home' : ($path === '/facilities' ? 'list' : 'missing');
$legalTitles = ['/privacy'=>'プライバシーポリシー', '/terms'=>'利用規約', '/about'=>'運営者情報'];
if (isset($legalTitles[$path])) $mode = 'legal';
$facility = null;
$filters = [];
foreach (['area','type','city','ward','q','page'] as $key) $filters[$key] = param($key);
try {
    $types = query("SELECT `type`, COUNT(*) AS count FROM facilities WHERE `isPublished` = 'true' GROUP BY `type` ORDER BY `type`")->fetchAll();
    $areas = query("SELECT `area`, COUNT(*) AS count FROM facilities WHERE `isPublished` = 'true' GROUP BY `area` ORDER BY `area`")->fetchAll();
    $count = array_sum(array_column($types, 'count'));
    if (preg_match('~^/facilities/([a-zA-Z0-9_-]+)$~D', $path, $matches)) {
        $facility = query("SELECT * FROM facilities WHERE `slug` = ? AND `isPublished` = 'true'", [$matches[1]])->fetch() ?: null;
        if ($facility) $mode = 'detail';
    }
    if ($mode === 'list') $result = search($filters);
    if ($mode === 'home') $featured = query("SELECT * FROM facilities WHERE `isPublished` = 'true' ORDER BY `facilityId` LIMIT 3")->fetchAll();
} catch (Throwable $error) {
    error_log($error->getMessage());
    http_response_code(503); header('Retry-After: 300');
    exit('<!doctype html><html lang="ja"><meta charset="utf-8"><title>一時的に利用できません</title><h1>一時的に利用できません</h1><p>時間をおいて再度お試しください。</p></html>');
}
if ($mode === 'missing') http_response_code(404);
$title = match ($mode) { 'home'=>'福岡市早良区の介護事業所を探す', 'list'=>'介護事業所を探す', 'detail'=>$facility['name'], 'legal'=>$legalTitles[$path], default=>'ページが見つかりません' };
function searchForm(array $filters, array $areas, array $types): void { ?>
<form class="search-form" action="/facilities" method="get" role="search">
  <div class="field"><label for="area">地域</label><select id="area" name="area"><option value="">掲載地域すべて</option><?php foreach ($areas as $a): ?><option value="<?= e($a['area']) ?>" <?= ($filters['area'] ?? '') === $a['area'] ? 'selected' : '' ?>><?= e($a['area']) ?></option><?php endforeach ?></select></div>
  <div class="field"><label for="type">介護サービス種別</label><select id="type" name="type"><option value="">すべてのサービス</option><?php foreach ($types as $t): ?><option value="<?= e($t['type']) ?>" <?= ($filters['type'] ?? '') === $t['type'] ? 'selected' : '' ?>><?= e($t['type']) ?>（<?= (int)$t['count'] ?>件）</option><?php endforeach ?></select></div>
  <div class="field keyword"><label for="q">キーワード</label><input id="q" name="q" type="search" maxlength="200" placeholder="事業所名・住所など" value="<?= e($filters['q'] ?? '') ?>"></div>
  <?php foreach (['city','ward'] as $key): if (($filters[$key] ?? '') !== ''): ?><input type="hidden" name="<?= $key ?>" value="<?= e($filters[$key]) ?>"><?php endif; endforeach ?>
  <button class="button" type="submit">検索する</button>
</form>
<?php }
function card(array $f): void { ?>
<article class="card">
  <div class="card-top"><span class="service-icon" aria-hidden="true"><?= match($f['type']) { '訪問介護'=>'⌂','居宅介護支援'=>'▤','通所介護'=>'☀',default=>'⌂' } ?></span><span class="badge"><?= e($f['type']) ?></span></div>
  <p class="eyebrow muted"><?= e($f['area']) ?></p>
  <h3><a href="<?= e(detailUrl($f)) ?>"><?= e($f['name']) ?></a></h3>
  <p class="address"><?= e($f['address']) ?></p>
  <div class="card-bottom"><span><?= e($f['tel'] ?: '電話番号未掲載') ?></span><a class="detail-link" href="<?= e(detailUrl($f)) ?>" aria-label="<?= e($f['name']) ?>の詳細を見る">詳細を見る</a></div>
</article>
<?php } ?>
<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title><?= e($title) ?> | H3 Incover Portal</title>
<meta name="description" content="福岡市早良区の介護事業所を地域・サービス種別・キーワードから検索。事業所の住所、電話番号などの基本情報をご案内します。">
<link rel="icon" href="/assets/favicon-h3.png"><link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<a class="skip" href="#main">本文へ移動</a>
<header class="header"><div class="wrap header-inner"><a class="brand" href="/"><span class="brand-mark">H3<span>incover</span></span><span>H3 Incover Portal<small>地域の介護事業所情報ポータル</small></span></a><nav aria-label="メインナビゲーション"><a href="/" <?= $mode==='home'?'aria-current="page"':'' ?>>ホーム</a><a class="nav-search" href="/facilities" <?= $mode==='list'?'aria-current="page"':'' ?>>介護事業所を探す</a></nav></div></header>
<main id="main">
<?php if ($mode === 'home'): ?>
<section class="hero"><div class="wrap"><p class="hero-label">福岡市早良区の介護事業所情報</p><h1>住み慣れた街で、<br>これからの安心を。</h1><p class="hero-copy">あなたやご家族に合った介護サービスを。<br>地域とサービスから、身近な事業所を探せます。</p><a class="button hero-button" href="/facilities">介護事業所を探す</a><p class="hero-count">福岡市早良区 <strong><?= $count ?></strong> 件掲載</p></div></section>
<div class="wrap home-search"><section class="search-panel" aria-labelledby="search-title"><h2 id="search-title">条件を選んで探す</h2><?php searchForm([], $areas, $types) ?></section></div>
<section class="wrap section"><div class="section-heading"><div><p class="eyebrow">SEARCH BY SERVICE</p><h2>サービス種別から探す</h2></div><a href="/facilities">すべての事業所を見る</a></div><div class="services"><?php foreach ($types as $t): ?><a class="service-card" href="<?= e(url(['type'=>$t['type']])) ?>"><span class="service-icon" aria-hidden="true"><?= match($t['type']) {'訪問介護'=>'⌂','居宅介護支援'=>'▤',default=>'☀'} ?></span><span><strong><?= e($t['type']) ?></strong><small><?= e(match($t['type']) {'訪問介護'=>'自宅での暮らしを支える','居宅介護支援'=>'介護の相談・ケアプランの作成','通所介護'=>'日中の介護・交流を支える',default=>'地域の介護サービス'}) ?></small></span><span class="service-count"><?= (int)$t['count'] ?><small>件</small></span></a><?php endforeach ?></div></section>
<section class="area-section"><div class="wrap section area-inner"><div><p class="eyebrow">SEARCH BY AREA</p><h2>地域から探す</h2><p class="muted">まずは福岡市早良区から。身近な介護サービスを見つけましょう。</p></div><?php foreach ($areas as $a): ?><a class="area-card" href="<?= e(url(['area'=>$a['area']])) ?>"><span>福岡県</span><strong><?= e($a['area']) ?></strong><span><?= (int)$a['count'] ?> 件の事業所</span></a><?php endforeach ?></div></section>
<section class="wrap section"><div class="section-heading"><div><p class="eyebrow">FACILITIES</p><h2>掲載事業所のご紹介</h2></div><a href="/facilities">一覧を見る</a></div><div class="cards"><?php foreach ($featured as $f) card($f) ?></div></section>
<?php elseif ($mode === 'list'): ?>
<div class="wrap section"><nav class="breadcrumb" aria-label="パンくず"><a href="/">ホーム</a><span>/</span><span>介護事業所を探す</span></nav><p class="eyebrow">FIND YOUR CARE</p><h1>介護事業所を探す</h1><p class="muted">地域・サービス種別・キーワードを組み合わせて検索できます。</p><section class="search-panel list-search" aria-label="検索条件"><?php searchForm($filters,$areas,$types) ?><div class="filter-note"><span>複数のキーワードはスペースで区切って入力できます。</span><a href="/facilities">条件をクリア</a></div></section>
<div class="results-heading"><h2>検索結果 <strong id="result-count"><?= $result['total'] ?></strong><span>件</span></h2><span class="muted"><?php if ($result['total']): ?><?= ($result['page']-1)*12+1 ?>–<?= min($result['page']*12,$result['total']) ?>件を表示<?php endif ?></span></div>
<?php if (array_filter($filters, fn($v,$k)=>$v!=='' && $k!=='page',ARRAY_FILTER_USE_BOTH)): ?><p class="applied">検索条件：<?= e(implode(' / ',array_filter(array_intersect_key($filters,array_flip(['area','city','ward','type','q']))))) ?></p><?php endif ?>
<?php if (!$result['total']): ?><div class="empty"><h2>条件に合う事業所が見つかりませんでした</h2><p>キーワードを短くするか、サービス種別の条件を変更してお試しください。</p><a class="button" href="/facilities">すべての事業所を見る</a></div><?php else: ?><div class="cards"><?php foreach ($result['rows'] as $f) card($f) ?></div><nav class="pagination" aria-label="ページ切り替え"><?php for ($p=1;$p<=$result['pages'];$p++): ?><a href="<?= e(url(array_merge($filters,['page'=>$p]))) ?>" <?= $p===$result['page']?'aria-current="page"':'' ?> aria-label="<?= $p ?>ページ目"><?= $p ?></a><?php endfor ?></nav><?php endif ?></div>
<?php elseif ($mode === 'detail'): ?>
<div class="wrap section"><nav class="breadcrumb" aria-label="パンくず"><a href="/">ホーム</a><span>/</span><a href="/facilities">介護事業所一覧</a><span>/</span><span><?= e($facility['name']) ?></span></nav><div class="detail-heading"><span class="badge"><?= e($facility['type']) ?></span><p class="eyebrow muted"><?= e($facility['area']) ?></p><h1><?= e($facility['name']) ?></h1><p class="muted"><?= e($facility['address']) ?></p></div>
<div class="detail-grid"><section class="info-panel"><h2>事業所の基本情報</h2><dl><?php foreach (['name'=>'事業所名','type'=>'サービス種別','officeNumber'=>'事業所番号','companyName'=>'運営法人','address'=>'所在地','tel'=>'電話番号','hours'=>'営業時間','serviceArea'=>'サービス提供地域','updatedAt'=>'データ更新日'] as $key=>$label): ?><div><dt><?= $label ?></dt><dd><?= e($facility[$key] ?: '未掲載') ?></dd></div><?php endforeach ?><div><dt>公式サイト</dt><dd><?php if(safeWebsite($facility['website'])): ?><a href="<?= e($facility['website']) ?>" target="_blank" rel="noopener noreferrer">公式サイトを開く</a><?php else: ?>未掲載<?php endif ?></dd></div></dl></section>
<aside><section class="contact-panel"><h2>お問い合わせ・アクセス</h2><p>サービス内容や利用条件、空き状況は、事業所へ直接ご確認ください。</p><?php if ($facility['tel'] && preg_match('/^[0-9+()\s-]+$/D',$facility['tel'])): ?><a class="button phone" href="tel:<?= e(preg_replace('/[^0-9+]/','',$facility['tel'])) ?>"><?= e($facility['tel']) ?><small>電話をかける</small></a><?php endif ?><?php if ($facility['address']): ?><a class="button secondary" href="https://www.google.com/maps/search/?api=1&amp;query=<?= rawurlencode($facility['address'].' '.$facility['name']) ?>" target="_blank" rel="noopener noreferrer">地図で所在地を確認</a><?php endif ?></section><section class="source-note"><h2>掲載情報について</h2><p>当サイトでは、公開されている介護事業所情報をもとに掲載しています。</p><p>最新のサービス内容や利用条件、空き状況などについては、各事業所へ直接お問い合わせください。</p></section></aside></div><div class="back-links"><a class="button secondary" href="<?= e(url(['area'=>$facility['area'],'type'=>$facility['type']])) ?>">同じ地域・サービスの事業所を見る</a><a href="/facilities">事業所一覧に戻る</a></div></div>
<?php elseif ($mode === 'legal'): ?><div class="wrap section legal-page"><nav class="breadcrumb" aria-label="パンくず"><a href="/">ホーム</a><span>/</span><span><?= e($title) ?></span></nav><article class="info-panel"><?php require dirname(__DIR__).'/src/legal.php'; ?></article></div>
<?php else: ?><section class="wrap section empty"><p class="eyebrow">404 NOT FOUND</p><h1>ページが見つかりません</h1><p>URLをご確認いただくか、事業所一覧からお探しください。</p><a class="button" href="/facilities">介護事業所を探す</a></section><?php endif ?>
</main>
<footer class="footer"><div class="wrap">
<div class="footer-grid">
  <div class="footer-intro">
    <a class="footer-brand" href="/"><span class="footer-mark" aria-hidden="true">H3</span>H3 Incover Portal</a>
    <p class="footer-note">地域の介護情報を、必要な人へ。<br>最新のサービス内容やご利用については、各事業所へお気軽にお問い合わせください。</p>
    <h2 class="footer-heading">H3 Incover Network</h2>
    <div class="network-cards">
      <a href="https://h3incover.com/" target="_blank" rel="noopener noreferrer"><strong>H3 Incover 公式サイト</strong><span>事業紹介・制作実績・お問い合わせ</span></a>
      <a href="https://info.h3incover.com/" target="_blank" rel="noopener noreferrer"><strong>H3 Incover INFO</strong><span>AI・Web・営業・介護の情報メディア</span></a>
      <a href="/"><strong>H3 Incover Portal</strong><span>介護事業所を探せる情報サイト</span></a>
      <a href="https://h3incover.com/care/" target="_blank" rel="noopener noreferrer"><strong>介護WEB事業</strong><span>介護事業所向けホームページ制作サービス</span></a>
    </div>
  </div>
  <nav class="footer-nav" aria-label="フッターナビゲーション"><h2 class="footer-heading">サイト案内</h2><a href="/">ホーム</a><a href="/facilities">介護事業所を探す</a><a href="https://h3incover.com/">お問い合わせ・事業案内</a></nav>
  <nav class="footer-nav" aria-label="運営情報"><h2 class="footer-heading">運営・ご利用について</h2><a href="/privacy">プライバシーポリシー</a><a href="/terms">利用規約</a><a href="/about">運営者情報</a><a href="https://info.h3incover.com/legal" target="_blank" rel="noopener noreferrer">特定商取引法に基づく表記</a></nav>
</div>
<p class="footer-note">現在の掲載地域：福岡市早良区。掲載件数はサービスごとに数えています。</p>
<div class="copyright"><span>© <?= date('Y') ?> H3 Incover</span><a href="/facilities">介護事業所一覧</a></div>
</div></footer>
</body></html>
