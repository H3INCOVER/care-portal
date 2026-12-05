<?php
// Only used by the local PHP built-in server. Never expose the project root.
$path = rawurldecode(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH) ?: '/');
if (preg_match('~^/assets/[a-zA-Z0-9_.-]+$~D', $path) && is_file(__DIR__.'/public'.$path)) return false;
require __DIR__.'/public/index.php';
