{{- define "webapp.backendUrl" -}}
http://python-backend:{{ .Values.python.service.port }}
{{- end }}
