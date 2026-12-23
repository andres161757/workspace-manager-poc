using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;
using WorkSpaceManager.BookingService.Data;
using WorkSpaceManager.Shared.DTOs;
using WorkSpaceManager.Shared.Models;
using Sut = WorkSpaceManager.BookingService.Services.BookingService;

namespace BookingService.UnitTests;

public class BookingServiceTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid User = Guid.NewGuid();
    private static readonly DateTime Today = DateTime.UtcNow.Date;

    private readonly BookingDbContext _db = new(new DbContextOptionsBuilder<BookingDbContext>()
        .UseInMemoryDatabase(Guid.NewGuid().ToString()).Options);
    private readonly Desk _desk = new() { TenantId = Tenant, FloorId = Guid.NewGuid(), DeskNumber = "A-01" };
    private readonly Sut _sut;

    public BookingServiceTests()
    {
        _db.Desks.Add(_desk);
        _db.SaveChanges();
        _sut = new Sut(_db, NullLogger<Sut>.Instance);
    }

    private CreateBookingRequest Request(int from = 9, int to = 11) => new()
    {
        DeskId = _desk.Id,
        BookingDate = Today,
        StartTime = TimeSpan.FromHours(from),
        EndTime = TimeSpan.FromHours(to)
    };

    [Fact]
    public async Task Crear_reserva_valida_queda_confirmada()
    {
        var result = await _sut.CreateBookingAsync(User, Tenant, Request());

        Assert.True(result.Success, result.Message);
        Assert.Equal(BookingStatus.Confirmed, result.Data!.Status);
    }

    [Theory]
    [InlineData(11, 9)]
    [InlineData(9, 9)]
    public async Task No_admite_fin_anterior_o_igual_al_inicio(int from, int to)
    {
        var result = await _sut.CreateBookingAsync(User, Tenant, Request(from, to));

        Assert.False(result.Success);
    }

    [Theory]
    [InlineData(10, 12, false)] // se pisa con la de 9 a 11
    [InlineData(11, 12, true)]  // empieza justo cuando acaba la otra
    public async Task Detecta_solapes_en_el_mismo_puesto(int from, int to, bool allowed)
    {
        await _sut.CreateBookingAsync(User, Tenant, Request());

        var second = await _sut.CreateBookingAsync(Guid.NewGuid(), Tenant, Request(from, to));

        Assert.Equal(allowed, second.Success);
    }

    [Fact]
    public async Task No_se_puede_reservar_un_puesto_de_otro_tenant()
    {
        var result = await _sut.CreateBookingAsync(User, Guid.NewGuid(), Request());

        Assert.False(result.Success);
        Assert.Equal("Desk not found", result.Message);
    }

    [Fact]
    public async Task Cancelar_libera_el_puesto()
    {
        var booking = await _sut.CreateBookingAsync(User, Tenant, Request());
        await _sut.CancelBookingAsync(booking.Data!.Id, User, Tenant, new CancelBookingRequest { Reason = "Viaje" });

        var again = await _sut.CreateBookingAsync(User, Tenant, Request());

        Assert.True(again.Success, again.Message);
    }

    [Fact]
    public async Task Check_out_exige_check_in_previo()
    {
        var booking = await _sut.CreateBookingAsync(User, Tenant, Request());
        var id = booking.Data!.Id;

        Assert.False((await _sut.CheckOutAsync(id, User, Tenant)).Success);
        Assert.True((await _sut.CheckInAsync(id, User, Tenant)).Success);
        Assert.True((await _sut.CheckOutAsync(id, User, Tenant)).Success);
    }
}
