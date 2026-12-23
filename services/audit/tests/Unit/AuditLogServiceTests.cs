using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using WorkSpaceManager.AuditService.Data;
using WorkSpaceManager.AuditService.Services;
using WorkSpaceManager.Shared.DTOs;

namespace AuditService.UnitTests;

public class AuditLogServiceTests
{
    private static readonly Guid Tenant = Guid.NewGuid();

    private readonly AuditLogService _sut = new(
        new AuditDbContext(new DbContextOptionsBuilder<AuditDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString()).Options),
        NullLogger<AuditLogService>.Instance);

    [Fact]
    public async Task Guarda_y_recupera_un_registro()
    {
        var created = await _sut.CreateAuditLogAsync(Tenant, new() { Action = "LOGIN", Resource = "Auth" });

        Assert.True(created.Success, created.Message);
        var read = await _sut.GetAuditLogByIdAsync(Tenant, created.Data!.Id);
        Assert.Equal("LOGIN", read.Data!.Action);
    }

    [Fact]
    public async Task No_devuelve_registros_de_otro_tenant()
    {
        var created = await _sut.CreateAuditLogAsync(Tenant, new() { Action = "LOGIN", Resource = "Auth" });

        Assert.False((await _sut.GetAuditLogByIdAsync(Guid.NewGuid(), created.Data!.Id)).Success);
    }
}
