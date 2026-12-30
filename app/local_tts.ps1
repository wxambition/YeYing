param([string]$encoded,[string]$wav)
$ErrorActionPreference='Stop'
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$s=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::new()
$v=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object Language -eq 'zh-CN' | Sort-Object { $_.Gender -ne 'Male' } | Select-Object -First 1
$s.Voice=$v
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$async=$s.SynthesizeTextToStreamAsync([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($encoded)))
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1 } | Select-Object -First 1
$t=$method.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null,@($async))
$stream=[IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($t.Result)
if($wav){
    $file=[IO.File]::Create($wav)
    try{$stream.CopyTo($file)}finally{$file.Dispose()}
    $v.DisplayName
}else{
    $player=New-Object System.Media.SoundPlayer $stream
    $player.PlaySync()
}
