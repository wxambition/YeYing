param([Parameter(Mandatory=$true)][string]$LoaderJar)
$ErrorActionPreference='Stop'
$loader=(Resolve-Path -LiteralPath $LoaderJar).Path
Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force ../build/classes | Out-Null
    $cp="../build/classes;$loader"
    javac -encoding UTF-8 -cp $loader -d ../build/classes Bridge.java ChatTest.java Test.java
    if($LASTEXITCODE){throw 'Compilation failed'}
    foreach ($test in 'night.ChatTest','night.Test') {
        java -ea -cp $cp $test
        if($LASTEXITCODE){throw "Test failed: $test"}
    }
    jar cf ../build/yeying.jar fabric.mod.json Mineflayer-LICENSE.txt -C ../build/classes night/Bridge.class
    if($LASTEXITCODE){throw 'Packaging failed'}
} finally {Pop-Location}
