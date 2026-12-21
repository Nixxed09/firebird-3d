using UnrealBuildTool;

public class Firebird : ModuleRules
{
    public Firebird(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "RenderCore", "ProceduralMeshComponent" });
        PublicDependencyModuleNames.AddRange(new[]
        {
            "Core", "CoreUObject", "Engine", "InputCore", "AIModule", "Slate", "SlateCore",
            "Sockets", "Networking", "HTTP", "Json", "AnimGraphRuntime", "NavigationSystem", "Niagara", "PhysicsCore"
        });
    }
}
