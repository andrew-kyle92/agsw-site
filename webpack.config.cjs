const path = require("path");


module.exports = (_, argv) => {
    const isProduction = argv.mode === "production";

    return {
        target: "browserslist",

        entry: {
            site: "./frontend/src/js/site.js",
            "theme-init": "./frontend/src/js/theme-init.js",
        },

        output: {
            path: path.resolve(
                __dirname,
                "static/bundles"
            ),

            filename: "[name].js",
            cssFilename: "[name].css",
            publicPath: "auto",

            clean: true,
        },

        experiments: {
            css: true,
        },

        module: {
            rules: [
                {
                    test: /\.js$/,
                    exclude: /node_modules/,
                    type: "javascript/auto"
                },
                {
                    test: /\.scss$/i,
                    type: "css/auto",
                    sideEffects: true,

                    use: [
                        {
                            loader: "sass-loader",

                            options: {
                                sassOptions: {
                                    quietDeps: true,
                                },
                            },
                        },
                    ],
                },
                {
                    test: /\.(woff2?|ttf|otf|eot)$/i,

                    type: "asset/resource",

                    generator: {
                        filename: "fonts/[name].[contenthash:8][ext]",
                    },
                },
                {
                    test: /\.(png|jpe?g|webp|svg|gif)$/i,

                    type: "asset/resource",

                    generator: {
                        filename: "images/[name].[contenthash:8][ext]",
                    },
                },
            ],
        },

        optimization: {
            usedExports: true,
            minimize: isProduction,
            runtimeChunk: false,
            splitChunks: false,
        },

        devtool: isProduction ? false : "source-map",
    };
};