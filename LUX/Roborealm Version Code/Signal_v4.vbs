' === RoboRealm VBScript to send color to Raspberry Pi ===
url = "http://192.168.0.20:5000/set"

' Get variable safely
val = GetVariable("BLOB_SIZE_COUNT")

' Handle missing, boolean, or numeric type
If IsEmpty(val) Or IsNull(val) Then
    val = 0
End If

If val = True Then
    count = 1
ElseIf val = False Then
    count = 0
Else
    count = CInt(val)
End If

' Decide color based on detection
If count > 0 Then
    data = "{""color"":""green""}"
Else
    data = "{""color"":""red""}"
End If

' Create HTTP request object
Set objHTTP = CreateObject("MSXML2.XMLHTTP")
objHTTP.open "POST", url, False
objHTTP.setRequestHeader "Content-Type", "application/json"
objHTTP.send data

' --- Optional pause between sends ---
' RoboRealm doesn’t have WScript.Sleep, so use this small loop as a delay
startTime = Timer
Do While Timer < startTime + 1  ' 1 second delay
    dummy = 1  ' just a placeholder
Loop
