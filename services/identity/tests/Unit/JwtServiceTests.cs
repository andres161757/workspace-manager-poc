using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using WorkSpaceManager.IdentityService.Data;
using WorkSpaceManager.IdentityService.Services;
using WorkSpaceManager.Shared.Models;

namespace IdentityService.UnitTests;

public class JwtServiceTests
{
    private readonly IdentityDbContext _db = new(new DbContextOptionsBuilder<IdentityDbContext>()
        .UseInMemoryDatabase(Guid.NewGuid().ToString()).Options);
    private readonly User _user = new() { TenantId = Guid.NewGuid(), Email = "ana@example.com", EmployeeId = "E1" };

    private JwtService Sut(string? secret) => new(
        new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?>
        {
            ["JWT:Secret"] = secret,
            ["JWT:AccessTokenExpirationMinutes"] = "15"
        }).Build(), _db, NullLogger<JwtService>.Instance);

    [Fact]
    public async Task El_token_lleva_tenant_roles_y_caducidad()
    {
        var raw = await Sut($"{Guid.NewGuid():N}{Guid.NewGuid():N}").GenerateAccessTokenAsync(_user, ["Admin"]);

        var token = new JwtSecurityTokenHandler().ReadJwtToken(raw);
        Assert.Equal(_user.TenantId.ToString(), token.Claims.Single(c => c.Type == "tenant_id").Value);
        Assert.Equal("Admin", token.Claims.Single(c => c.Type == ClaimTypes.Role).Value);
        Assert.InRange(token.ValidTo, DateTime.UtcNow.AddMinutes(14), DateTime.UtcNow.AddMinutes(16));
    }

    [Fact]
    public async Task Sin_secreto_configurado_no_firma()
    {
        await Assert.ThrowsAsync<InvalidOperationException>(() => Sut(null).GenerateAccessTokenAsync(_user, []));
    }

    [Theory]
    [InlineData(false, 1, true)]
    [InlineData(true, 1, false)]   // revocado
    [InlineData(false, -1, false)] // caducado
    public async Task Valida_el_refresh_token(bool revoked, int days, bool expected)
    {
        _db.Users.Add(_user);
        _db.RefreshTokens.Add(new RefreshToken
        {
            TenantId = _user.TenantId,
            UserId = _user.Id,
            Token = "t",
            IsRevoked = revoked,
            ExpiresAt = DateTime.UtcNow.AddDays(days)
        });
        await _db.SaveChangesAsync();

        Assert.Equal(expected, (await Sut("x").ValidateRefreshTokenAsync("t")).IsValid);
    }
}
