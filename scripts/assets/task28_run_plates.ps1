# task28_run_plates.ps1 - Run all 19 plate edits sequentially
# Each node call writes JSON result to a .result.json file beside the raw output
# Usage: cd <repo root>; .\scripts\assets\task28_run_plates.ps1

$repo = "C:\Projects\Web\mamak-mania-2d"
$raw  = "$repo\assets\_raw\task-20261129-28"
$ref  = "$repo\assets\reference"
$prmp = "$repo\assets\prompts\task-20261129-28"
$edit = "$repo\scripts\assets\task28_plate_edit.mjs"

# (screen_id, size_name, ref_name, api_size)
$plates = @(
  @("R01","desktop","R01-preloader.desktop.png","1536x1024"),
  @("R01","phone",  "R01-preloader.phone.png",  "1536x1024"),
  @("R02","desktop","R02-title.desktop.png",     "1536x1024"),
  @("R02","phone",  "R02-title.phone.png",        "1536x1024"),
  @("R03","desktop","R03-mode-select.desktop.png","1536x1024"),
  @("R03","phone",  "R03-mode-select.phone.png",  "1536x1024"),
  @("R04","desktop","R04-how-to-play.desktop.png","1536x1024"),
  @("R04","phone",  "R04-how-to-play.phone.png",  "1536x1024"),
  @("R04b","desktop","R04b-how-to-play-p2.desktop.png","1536x1024"),
  @("R04b","phone",  "R04b-how-to-play-p2.phone.png",  "1536x1024"),
  @("R09","desktop","R09-pause.desktop.png",      "1536x1024"),
  @("R09","phone",  "R09-pause.phone.png",         "1536x1024"),
  @("R10","desktop","R10-results.desktop.png",    "1536x1024"),
  @("R10","phone",  "R10-results.phone.png",       "1536x1024"),
  @("R11","desktop","R11-high-scores.desktop.png","1536x1024"),
  @("R11","phone",  "R11-high-scores.phone.png",  "1536x1024"),
  @("R12","desktop","R12-settings.desktop.png",   "1536x1024"),
  @("R12","phone",  "R12-settings.phone.png",      "1536x1024"),
  @("R13","portrait","R13-rotate-prompt.portrait.png","1024x1536")
)

$total = 0; $ok = 0; $skip = 0; $fail = 0

foreach ($p in $plates) {
  $screen = $p[0]; $size = $p[1]; $refName = $p[2]; $apiSize = $p[3]
  $rawPng  = "$raw\plate_$screen.$size.raw.png"
  $resJson = "$raw\plate_$screen.$size.result.json"
  $refPng  = "$ref\$refName"
  $prompt  = "$prmp\prompt_A_$screen.txt"

  Write-Output "[$screen $size] -> plate_$screen.$size.raw.png"

  if (Test-Path $rawPng) {
    Write-Output "  already exists, skip"
    $skip++; $total++
    continue
  }

  if (-not (Test-Path $refPng)) {
    Write-Output "  SKIP: reference not found"
    $fail++; $total++
    continue
  }

  if (-not (Test-Path $prompt)) {
    Write-Output "  SKIP: prompt not found"
    $fail++; $total++
    continue
  }

  $t0 = Get-Date
  node $edit $refPng $prompt $rawPng "--size" $apiSize "--quality" "high" > $resJson 2>&1
  $exitCode = $LASTEXITCODE
  $elapsed = [int]((Get-Date) - $t0).TotalSeconds

  if (Test-Path $rawPng) {
    $sz = (Get-Item $rawPng).Length
    Write-Output "  OK in ${elapsed}s, $sz bytes"
    $ok++
  } else {
    $errContent = if (Test-Path $resJson) { Get-Content $resJson -Raw } else { "(no result file)" }
    Write-Output "  FAIL (exit=$exitCode, ${elapsed}s): $errContent"
    $fail++
  }
  $total++
}

Write-Output "`nSummary: $ok OK, $skip skipped, $fail failed out of $total"
