using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using OpenRA;

// Private read-only verifier. Stream the same top-level definitions as the official
// general utility for the active mod without any scenario or map-specific overrides.
public static class BatchDefinitions
{
    public static int Main(string[] args)
    {
        if (args.Length != 3) throw new ArgumentException("engine root, mod path, new output");
        string engine = Path.GetFullPath(args[0]);
        string search = Path.GetFullPath(args[1]);
        string output = Path.GetFullPath(args[2]);
        if (!File.Exists(Path.Combine(search, "cameo", "mod.yaml")) || File.Exists(output))
            throw new ArgumentException("missing mod or existing receipt");
        var sw = Stopwatch.StartNew();
        Platform.OverrideEngineDir(engine);
        Log.AddChannel("perf", null);
        Log.AddChannel("debug", null);
        Game.InitializeSettings(Arguments.Empty);
        var mods = new InstalledMods(new[] { search }, Array.Empty<string>());
        if (!mods.ContainsKey("cameo")) throw new InvalidDataException("producer not found");
        using var mod = new ModData(mods["cameo"], mods);
        Game.ModData = mod;
        using var stream = new FileStream(output, FileMode.CreateNew, FileAccess.Write);
        using var writer = new Utf8JsonWriter(stream);
        writer.WriteStartObject();
        writer.WriteString("search", search);
        writer.WriteString("engine", engine);
        void Dump(string kind, IEnumerable<string> paths)
        {
            var source = paths.ToArray();
            var nodes = MiniYaml.Load(mod.DefaultFileSystem, source, null);
            writer.WriteStartObject(kind);
            var keys = new HashSet<string>(StringComparer.Ordinal);
            foreach (var n in nodes)
            {
                if (string.IsNullOrEmpty(n.Key) || !keys.Add(n.Key))
                    throw new InvalidDataException("blank or duplicate " + kind + " " + n.Key);
                writer.WriteString(n.Key, n.Value.Nodes.WriteToString());
            }
            writer.WriteEndObject();
            Console.WriteLine(kind + " " + nodes.Count + " (" + source.Length + " sources) in " + sw.ElapsedMilliseconds + "ms");
            writer.WriteStartArray(kind + "_sources");
            foreach (var s in source) writer.WriteStringValue(s);
            writer.WriteEndArray();
        }
        Dump("rules", mod.Manifest.Rules);
        Dump("weapons", mod.Manifest.Weapons);
        writer.WriteNumber("milliseconds", sw.ElapsedMilliseconds);
        writer.WriteEndObject();
        return 0;
    }
}