$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$dir = Join-Path $root 'static/audio'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$voice = New-Object -ComObject SAPI.SpVoice
$voice.Voice = $voice.GetVoices('Language=409').Item(0)
$voice.Rate = -1
$source = Get-Content -LiteralPath (Join-Path $root 'static/js/studio.js') -Raw -Encoding UTF8
$words = [regex]::Matches($source, '[a-z]+(?=[\u4e00-\u9fff])') | ForEach-Object { $_.Value } | Sort-Object -Unique
foreach ($word in $words) {
    $stream = New-Object -ComObject SAPI.SpFileStream
    $stream.Format.Type = 22
    $stream.Open((Join-Path $dir "$word.wav"), 3, $false)
    $voice.AudioOutputStream = $stream
    $voice.Speak($word) | Out-Null
    $stream.Close()
}
$words.Count
