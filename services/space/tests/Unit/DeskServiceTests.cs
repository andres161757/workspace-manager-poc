using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using WorkSpaceManager.Shared.DTOs;
using WorkSpaceManager.Shared.Models;
using WorkSpaceManager.SpaceManagementService.Data;
using WorkSpaceManager.SpaceManagementService.Services;

namespace SpaceManagementService.UnitTests;

public class DeskServiceTests
{
    private static readonly Guid Tenant = Guid.NewGuid();

    private readonly SpaceDbContext _db = new(new DbContextOptionsBuilder<SpaceDbContext>()
        .UseInMemoryDatabase(Guid.NewGuid().ToString()).Options);
    private readonly Floor _floor;
    private readonly DeskService _sut;

    public DeskServiceTests()
    {
        _floor = new Floor
        {
            TenantId = Tenant,
            Name = "Planta 1",
            Building = new Building { TenantId = Tenant, Name = "Central" }
        };
        _db.Floors.Add(_floor);
        _db.SaveChanges();
        _sut = new DeskService(_db, NullLogger<DeskService>.Instance);
    }

    private CreateDeskRequest Request(string number = "A-01") => new() { FloorId = _floor.Id, DeskNumber = number };

    [Fact]
    public async Task Crear_puesto_actualiza_el_contador_de_la_planta()
    {
        var result = await _sut.CreateDeskAsync(Tenant, Request());

        Assert.True(result.Success, result.Message);
        Assert.Equal(1, _floor.TotalDesks);
    }

    [Fact]
    public async Task No_admite_dos_puestos_con_el_mismo_numero()
    {
        await _sut.CreateDeskAsync(Tenant, Request());

        Assert.False((await _sut.CreateDeskAsync(Tenant, Request())).Success);
        Assert.True((await _sut.CreateDeskAsync(Tenant, Request("A-02"))).Success);
    }

    [Fact]
    public async Task Un_tenant_no_ve_los_puestos_de_otro()
    {
        var desk = await _sut.CreateDeskAsync(Tenant, Request());

        Assert.True((await _sut.GetDeskByIdAsync(desk.Data!.Id, Tenant)).Success);
        Assert.False((await _sut.GetDeskByIdAsync(desk.Data.Id, Guid.NewGuid())).Success);
    }
}
