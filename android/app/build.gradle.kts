import java.util.Properties

plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

// Python of the same version as the phone's, needed only while building.
// Set it in local.properties if this does not find it.
val local = Properties().apply {
    val file = rootProject.file("local.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}
val pythonForBuild: String = local.getProperty("buildPython")
    ?: providers.exec { commandLine("uv", "python", "find", "3.13") }
        .standardOutput.asText.get().trim()

// The release key is never in this repository. See README.md.
val signing = Properties().apply {
    val file = rootProject.file("signing.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}

android {
    namespace = "com.blinksoft.ledgames"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.blinksoft.ledgames"
        minSdk = 26
        targetSdk = 36
        versionCode = 13
        versionName = "1.2.0-android.13"
        testInstrumentationRunner = "com.blinksoft.ledgames.TwoFingers"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
    }
    signingConfigs {
        if (signing.containsKey("storeFile")) create("release") {
            storeFile = rootProject.file(signing.getProperty("storeFile"))
            storePassword = signing.getProperty("storePassword")
            keyAlias = signing.getProperty("keyAlias")
            keyPassword = signing.getProperty("keyPassword")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    androidResources { noCompress += "zip" }
}

chaquopy {
    defaultConfig {
        version = "3.13"
        buildPython(pythonForBuild)
        pip { install("numpy==1.26.2") }
    }
}

// Copies the menu and the games, as they are, into one zip for the app.
abstract class StageGames : DefaultTask() {
    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val sources: ConfigurableFileCollection

    @get:Input abstract val python: Property<String>
    @get:Internal abstract val script: RegularFileProperty
    @get:OutputDirectory abstract val output: DirectoryProperty
    @get:Inject abstract val runner: ExecOperations

    @TaskAction
    fun run() {
        runner.exec {
            commandLine(python.get(), script.get().asFile.path,
                output.get().asFile.path)
        }
    }
}

val stageGames = tasks.register<StageGames>("stageGames") {
    val repo = rootProject.projectDir.parentFile
    script.set(rootProject.file("stage_android.py"))
    python.set(pythonForBuild)
    sources.from(rootProject.file("stage_android.py"),
        rootProject.file("GESTURES.md"),
        repo.resolve("main.py"), repo.resolve("menu.py"),
        repo.resolve("gamepad.py"), repo.resolve("gamepad_keys.py"),
        repo.resolve("games.json"), repo.resolve("assets/icon.png"),
        fileTree(repo.resolve("games")) {
            include("*/*.py", "*/assets/**", "*/games/*/*.py",
                "*/games/*/table.json", "*/games/*/assets/**")
        })
}
androidComponents {
    onVariants { variant ->
        variant.sources.assets
            ?.addGeneratedSourceDirectory(stageGames, StageGames::output)
    }
}
