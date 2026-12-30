param([switch]$Voice)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$pin='a678dd2a9a63a701b5b6de41af6f2fc021310947'
$src=Join-Path $PSScriptRoot 'mindcraft'
$dir=Join-Path $PSScriptRoot 'runtime/mindcraft-ref'
function Check-Exit { if ($LASTEXITCODE -ne 0) {throw "Installation failed ($LASTEXITCODE)"} }
if (!(Test-Path "$dir/.git")) {
    if (Test-Path $dir) {throw 'Unexpected folder at runtime/mindcraft-ref'}
    git init -q $dir
    Check-Exit
}
if (!(Test-Path "$dir/package.json")) {
    git -C $dir -c core.autocrlf=false fetch --depth=1 https://github.com/mindcraft-bots/mindcraft.git $pin
    Check-Exit
    git -C $dir -c core.autocrlf=false checkout --detach FETCH_HEAD
    Check-Exit
}
if ((git -C $dir rev-parse HEAD) -ne $pin) {throw 'Unexpected upstream revision'}
git -C $dir diff --quiet -- package.json
if ($LASTEXITCODE -eq 0) {
    git -C $dir apply --whitespace=nowarn "$src/upstream.patch"
    Check-Exit
}
git -C $dir apply --reverse --check --quiet "$src/upstream.patch"
Check-Exit
Copy-Item "$src/launch.js" "$dir/yeying.js"
Copy-Item "$src/yeying.js" "$dir/src/models/yeying.js"
Copy-Item "$src/personality.mjs","$src/yeying_io.js","$src/package-lock.json" $dir
Push-Location $dir
try {
    npm.cmd ci --ignore-scripts --no-audit --no-fund
    Check-Exit
    node node_modules/patch-package/index.js --error-on-fail
    Check-Exit
    node --input-type=module -e "import './src/agent/agent.js';import './src/models/yeying.js';import './yeying_io.js'"
    Check-Exit
} finally {Pop-Location}
if ($Voice) {
    python -m pip install --only-binary=:all: --target runtime/voice_deps sherpa-onnx==2.0.4 numpy sounddevice
    Check-Exit
    New-Item -ItemType Directory -Force runtime/sensevoice | Out-Null
    $url='https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/main'
    foreach($file in @('tokens.txt','model.int8.onnx')){
        $hash='f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc'
        $target='tokens.txt'
        if($file -eq 'model.int8.onnx'){
            $hash='c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51'
            $target='verified.onnx'
        }
        curl.exe -fL --retry 2 -o "runtime/sensevoice/$file.part" "$url/$file"
        Check-Exit
        if((Get-FileHash "runtime/sensevoice/$file.part").Hash -ne $hash){throw 'Voice checksum mismatch'}
        Move-Item -Force "runtime/sensevoice/$file.part" "runtime/sensevoice/$target"
    }
}
Write-Output 'Ready. Configure players before launching control.cmd.'
