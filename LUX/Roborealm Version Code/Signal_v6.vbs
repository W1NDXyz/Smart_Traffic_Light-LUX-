'=============================
' RoboRealm VBScript for Traffic Light Control with Hysteresis
'=============================
'
' Purpose:
'   - Detects object presence from RoboRealm variable (e.g., "BLOB_SIZE_COUNT")
'   - Adds hysteresis to prevent flickering (requires stable detection for N frames)
'   - Sends HTTP POST to Raspberry Pi:
'       -> /set  {"color":"green","mode":"force"}  when detection is stable
'       -> /release                                when detection lost
'
'=============================

' Pi server URLs (change IP if different)
url_set = "http://192.168.0.20:5000/set"
url_release = "http://192.168.0.20:5000/release"

' === Configure variable and hysteresis parameters ===
objVar = "BLOB_SIZE_COUNT"   ' Change to your actual RoboRealm detection variable
detectThreshold = 1          ' Minimum count value to consider as "object detected"
hysteresisUp = 3             ' Frames required before triggering "detected"
hysteresisDown = 3           ' Frames required before triggering "not detected"

' === Read current detection value ===
val = GetVariable(objVar)
If IsEmpty(val) Or IsNull(val) Then val = 0

' Convert to numeric
On Error Resume Next
count = CInt(val)
If Err.Number <> 0 Then
  count = 0
  Err.Clear
End If
On Error GoTo 0

' === Retrieve or initialize persistent counters ===
stableUp = GetVariable("TRAFFIC_STABLE_UP")
stableDown = GetVariable("TRAFFIC_STABLE_DOWN")
prevState = GetVariable("TRAFFIC_LAST_STATE")

If IsEmpty(stableUp) Then stableUp = 0
If IsEmpty(stableDown) Then stableDown = 0
If IsEmpty(prevState) Then prevState = "none"

' === Update hysteresis counters ===
If count >= detectThreshold Then
    stableUp = stableUp + 1
    stableDown = 0
Else
    stableDown = stableDown + 1
    stableUp = 0
End If

' === Determine current logical state ===
If stableUp >= hysteresisUp Then
    curState = "detected"
ElseIf stableDown >= hysteresisDown Then
    curState = "not"
Else
    curState = prevState   ' hold previous state if still unstable
End If

' === Send signal only if state changed ===
If curState <> prevState Then
    If curState = "detected" Then
        ' Force green
        json = "{""color"":""green"",""mode"":""force""}"
        Set http = CreateObject("MSXML2.XMLHTTP")
        http.open "POST", url_set, False
        http.setRequestHeader "Content-Type", "application/json"
        http.send json
        SetVariable "HTTP_Response", http.responseText
        SetVariable "TRAFFIC_LOG", "Force Green sent at " & Now
    ElseIf curState = "not" Then
        ' Release back to normal
        Set http = CreateObject("MSXML2.XMLHTTP")
        http.open "POST", url_release, False
        http.setRequestHeader "Content-Type", "application/json"
        http.send ""
        SetVariable "HTTP_Response", http.responseText
        SetVariable "TRAFFIC_LOG", "Release sent at " & Now
    End If
End If

' === Save state and counters ===
SetVariable "TRAFFIC_LAST_STATE", curState
SetVariable "TRAFFIC_STABLE_UP", stableUp
SetVariable "TRAFFIC_STABLE_DOWN", stableDown
SetVariable "DEBUG_RUNNING", Now

