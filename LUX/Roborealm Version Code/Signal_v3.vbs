' === RoboRealm VBScript to send color to Raspberry Pi ===
url = "http://192.168.0.20:5000/set"

' Get variable safely
val = GetVariable("BLOB_SIZE_COUNT")

' Handle possible boolean or string/numeric type
If IsEmpty(val) Or IsNull(val) Then
    val = 0
End If

' Convert True/False into numeric
If val = True Then
    count = 1
ElseIf val = False Then
    count = 0
Else
    count = CInt(val)
End If

' Decide color
If count > 0 Then
    data = "{""color"":""green""}"
Else
    data = "{""color"":""red""}"
End If

' Create HTTP request
Set objHTTP = CreateObject("MSXML2.XMLHTTP")
objHTTP.open "POST", url, False
objHTTP.setRequestHeader "Content-Type", "application/json"
objHTTP.send data

' Optional: slow down update rate (avoid flooding Pi)
WScript.Sleep 1000
