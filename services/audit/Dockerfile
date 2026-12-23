# Contexto de build: raiz del repositorio
FROM --platform=$BUILDPLATFORM mcr.microsoft.com/dotnet/sdk:8.0 AS build
ARG TARGETARCH
ARG VERSION=0.0.0-dev
WORKDIR /w
COPY Directory.Build.props .editorconfig ./
COPY libs/ libs/
COPY services/audit/src/ services/audit/src/
RUN dotnet publish services/audit/src/AuditService.csproj -c Release -o /out \
    -p:RestoreLockedMode=true -p:Version=$VERSION -p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:8.0
WORKDIR /app
COPY --from=build /out .
ENV ASPNETCORE_URLS=http://+:80
USER $APP_UID
EXPOSE 80
ENTRYPOINT ["dotnet", "WorkSpaceManager.AuditService.dll"]
