{{- define "laravel.selectorLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "laravel.labels" -}}
{{ include "laravel.selectorLabels" . }}
app.kubernetes.io/component: web
{{ include "laravel.commonLabels" . }}
{{- end }}

{{- define "laravel.migrationLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}-migrations
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/component: migrations
{{ include "laravel.commonLabels" . }}
{{- end }}

{{- define "laravel.commonLabels" -}}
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

{{- define "laravel.podDefaults" -}}
automountServiceAccountToken: false
enableServiceLinks: false
imagePullSecrets:
  - name: {{ .Values.image.pullSecret }}
nodeSelector:
  kubernetes.io/arch: arm64
  kubernetes.io/os: linux
{{- end }}

{{- define "laravel.workerAffinity" -}}
nodeAffinity:
  requiredDuringSchedulingIgnoredDuringExecution:
    nodeSelectorTerms:
      - matchExpressions:
          - key: node-role.kubernetes.io/control-plane
            operator: DoesNotExist
          - key: node-role.kubernetes.io/master
            operator: DoesNotExist
{{- end }}

{{- define "laravel.runtime" -}}
envFrom:
  - configMapRef:
      name: {{ .Release.Name }}-config
env:
  {{- include "laravel.secretEnv" . | nindent 2 }}
resources:
  {{- toYaml .Values.resources | nindent 2 }}
{{- end }}
