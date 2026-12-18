{{- define "laravel.selectorLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "laravel.labels" -}}
{{ include "laravel.selectorLabels" . }}
app.kubernetes.io/component: web
app.kubernetes.io/part-of: kube
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version | replace "+" "_" }}
{{- end }}

{{- define "laravel.image" -}}
{{ printf "%s@%s" .Values.image.repository .Values.image.digest }}
{{- end }}

{{- define "laravel.secretEnv" -}}
- name: APP_KEY
  valueFrom:
    secretKeyRef:
      name: {{ .Values.appKeySecret }}
      key: APP_KEY
- name: DB_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ .Values.mysql.passwordSecret }}
      key: DB_PASSWORD
{{- end }}
